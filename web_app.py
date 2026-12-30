"""Local-only browser interface for the workout planner."""

import argparse
import csv
import json
import secrets
from dataclasses import asdict
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from agent.config import Config, load_config
from agent.logger import HistoryChangedError, Workout, WorkoutLogger
from agent.planner import WorkoutPlanner
from main import ManualWorkout

WEB_DIR = Path(__file__).resolve().parent / "web"
MAX_RESTORE_SIZE = 32 * 1024 * 1024
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
}
EXERCISE_GROUPS = {
    "Legs": ("Squats", "Romanian Deadlifts", "Deadlifts", "Leg Press",
             "Leg Curls", "Leg Extensions", "Calf Raises"),
    "Chest": ("Bench Press", "Dumbbell Bench Press", "Incline Barbell Press",
              "Incline Dumbbell Press", "Decline Barbell Press", "Decline Dumbbell Press",
              "Dumbbell Chest Fly", "Cable Chest Fly"),
    "Back": ("Barbell Rows", "Pull-ups", "Lat Pulldown", "Rack Pulls", "Seated Cable Row"),
    "Shoulders": ("Overhead Press", "Lateral Raises", "Face Pulls", "Reverse Flyes"),
    "Biceps": ("Barbell Curls", "Dumbbell Curls", "Hammer Curls", "Cable Curls",
               "Preacher Curls", "Concentration Curls", "Incline Dumbbell Curls"),
    "Triceps": ("Tricep Dips", "Tricep Rope Pushdown"),
}


class DeleteWorkout(BaseModel):
    model_config = ConfigDict(extra="forbid")
    index: int = Field(ge=0, strict=True)
    revision: str = Field(strict=True, min_length=64, max_length=64)


class UpdateWorkout(DeleteWorkout):
    workout: ManualWorkout


class RestoreBackup(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: str = Field(strict=True, min_length=64, max_length=64)
    csv: str = Field(strict=True)


class BackupWorkout(ManualWorkout):
    rpe: int = Field(ge=0, le=10, strict=True)


def validate_backup(content: bytes) -> None:
    _, rows = WorkoutLogger.parse_csv(content)
    for number, row in enumerate(rows, start=2):
        try:
            raw_date = row["date"]
            parsed_date = date.fromisoformat(raw_date[:10])
            if parsed_date.isoformat() != raw_date[:10]:
                raise ValueError("Date must use YYYY-MM-DD.")
            if len(raw_date) > 10:
                datetime.fromisoformat(raw_date)
            entry = BackupWorkout(
                date=parsed_date, exercise=row["exercise"], sets=int(row["sets"]),
                reps=int(row["reps"]), weight_kg=float(row["weight_kg"]),
                rpe=int(row["rpe"]), notes=row["notes"],
            )
            workout_from_entry(entry)
        except (ValueError, ValidationError) as error:
            raise ValueError(f"Invalid workout on CSV row {number}: {error}") from error


def workout_from_entry(entry: ManualWorkout) -> Workout:
    if not entry.exercise.strip():
        raise ValueError("Exercise must not be blank.")
    return Workout(
        date=entry.date.isoformat(), exercise=entry.exercise.strip(),
        sets=entry.sets, reps=entry.reps, weight_kg=entry.weight_kg,
        rpe=entry.rpe, notes=entry.notes,
    )


class WorkoutServer(HTTPServer):
    def __init__(self, address: tuple[str, int], config: Config):
        if address[0] != "127.0.0.1":
            raise ValueError("The interface must bind to 127.0.0.1.")
        if config.data.source != "csv":
            raise ValueError("Only CSV storage is currently supported.")
        self.config = config
        self.logger = WorkoutLogger(config.data.csv_path)
        self.token = secrets.token_urlsafe(32)
        super().__init__(address, WorkoutHandler)


class WorkoutHandler(BaseHTTPRequestHandler):
    server: WorkoutServer

    def send_content(self, status: int, content: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(content)

    def send_json(self, status: int, data: dict) -> None:
        self.send_content(status, json.dumps(data, ensure_ascii=False).encode("utf-8"),
                          "application/json; charset=utf-8")

    def valid_host(self) -> bool:
        port = self.server.server_port
        return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

    def do_GET(self) -> None:
        if not self.valid_host():
            self.send_json(400, {"error": "Invalid host."})
            return
        path = urlsplit(self.path).path
        if path in ASSETS:
            filename, content_type = ASSETS[path]
            self.send_content(200, (WEB_DIR / filename).read_bytes(), content_type)
        elif path == "/api/backup":
            try:
                content = self.server.logger.backup()
            except OSError as error:
                self.send_json(500, {"error": f"Could not download backup: {error}"})
                return
            self.send_content(200, content, "text/csv; charset=utf-8")
        elif path == "/api/state":
            try:
                planner = WorkoutPlanner(self.server.logger, self.server.config.model_dump())
                plan = [asdict(day) for day in planner.build_week()]
                revision, all_history = self.server.logger.get_indexed_history()
                choices = {}
                groups = []
                for name, exercises in EXERCISE_GROUPS.items():
                    group = []
                    for exercise in exercises:
                        if exercise.casefold() not in choices:
                            choices[exercise.casefold()] = exercise
                            group.append(exercise)
                    groups.append({"name": name, "exercises": sorted(group, key=str.casefold)})
                other = {}
                for split in WorkoutPlanner.SPLIT_TEMPLATES.values():
                    for exercises in split.values():
                        for exercise in exercises:
                            if exercise.casefold() not in choices:
                                choices[exercise.casefold()] = exercise
                                other[exercise.casefold()] = exercise
                for workout in all_history:
                    exercise = workout["exercise"].strip()
                    if exercise and exercise.casefold() not in choices:
                        choices[exercise.casefold()] = exercise
                        other[exercise.casefold()] = exercise
                if other:
                    groups.append({"name": "Other exercises", "exercises": sorted(other.values(), key=str.casefold)})
                history = all_history[:30]
                workouts_by_date = {}
                for workout in all_history:
                    date = workout["date"][:10]
                    workouts_by_date.setdefault(date, []).append(workout)
                past_workouts = [
                    {"date": date, "workouts": workouts_by_date[date]}
                    for date in sorted(workouts_by_date, reverse=True)
                ]
            except (OSError, ValueError, KeyError, csv.Error) as error:
                self.send_json(500, {"error": f"Could not load workout data: {error}"})
                return
            self.send_json(200, {
                "plan": plan, "history": history, "past_workouts": past_workouts, "revision": revision,
                "exercises": sorted(choices.values(), key=str.casefold),
                "exercise_groups": groups,
                "token": self.server.token,
            })
        else:
            self.send_json(404, {"error": "Not found."})

    def do_POST(self) -> None:
        if not self.valid_host():
            self.send_json(400, {"error": "Invalid host."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            limit = MAX_RESTORE_SIZE if self.path == "/api/backup/restore" else 16384
            if not 0 < length <= limit:
                raise ValueError("Invalid request size.")
            body = self.rfile.read(length)
        except ValueError as error:
            self.send_json(400, {"error": str(error)})
            return
        origin = self.headers.get("Origin")
        host = self.headers["Host"]
        token = self.headers.get("X-Workout-Token", "")
        if (origin != f"http://{host}"
                or not token.isascii() or not secrets.compare_digest(token, self.server.token)):
            self.send_json(403, {"error": "Request not authorized. Refresh the page and try again."})
            return
        if self.path not in ("/api/workouts", "/api/workouts/update", "/api/workouts/delete",
                             "/api/backup/restore"):
            self.send_json(404, {"error": "Not found."})
            return
        if self.headers.get_content_type() != "application/json":
            self.send_json(415, {"error": "Expected JSON."})
            return
        try:
            if self.path == "/api/workouts":
                workout = workout_from_entry(ManualWorkout.model_validate_json(body))
                if not self.server.logger.log_workout(workout):
                    self.send_json(500, {"error": "Could not save your workout. Check the terminal for details."})
                    return
                self.send_json(201, {"message": "Workout saved."})
            elif self.path == "/api/workouts/update":
                update = UpdateWorkout.model_validate_json(body)
                self.server.logger.change_workout(
                    update.index, update.revision, workout_from_entry(update.workout)
                )
                self.send_json(200, {"message": "Workout updated."})
            elif self.path == "/api/workouts/delete":
                deletion = DeleteWorkout.model_validate_json(body)
                self.server.logger.change_workout(deletion.index, deletion.revision)
                self.send_json(200, {"message": "Workout deleted."})
            else:
                backup = RestoreBackup.model_validate_json(body)
                content = backup.csv.encode("utf-8")
                validate_backup(content)
                self.server.logger.restore(content, backup.revision)
                self.send_json(200, {"message": "Backup restored."})
        except ValidationError as error:
            messages = [f"{'.'.join(map(str, item['loc']))}: {item['msg']}" for item in error.errors()]
            self.send_json(400, {"error": "; ".join(messages)})
            return
        except (ValueError, csv.Error) as error:
            self.send_json(400, {"error": str(error)})
            return
        except HistoryChangedError as error:
            self.send_json(409, {"error": str(error)})
            return
        except OSError as error:
            self.send_json(500, {"error": f"Could not update workout: {error}"})


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the local workout interface.")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    try:
        server = WorkoutServer(("127.0.0.1", args.port), load_config())
    except (OSError, ValueError, ValidationError) as error:
        parser.exit(1, f"Could not start: {error}\n")
    print(f"Open http://127.0.0.1:{server.server_port} in your browser. Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
