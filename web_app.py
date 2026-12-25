"""Local-only browser interface for the workout planner."""

import argparse
import json
import secrets
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import ValidationError

from agent.config import Config, load_config
from agent.logger import Workout, WorkoutLogger
from agent.planner import WorkoutPlanner
from main import ManualWorkout

WEB_DIR = Path(__file__).resolve().parent / "web"
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
}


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
        elif path == "/api/state":
            try:
                planner = WorkoutPlanner(self.server.logger, self.server.config.model_dump())
                plan = [asdict(day) for day in planner.build_week()]
                history = [workout.to_dict() for workout in self.server.logger.get_history(days=30)]
            except (OSError, ValueError, KeyError) as error:
                self.send_json(500, {"error": f"Could not load workout data: {error}"})
                return
            self.send_json(200, {"plan": plan, "history": history, "token": self.server.token})
        else:
            self.send_json(404, {"error": "Not found."})

    def do_POST(self) -> None:
        if not self.valid_host():
            self.send_json(400, {"error": "Invalid host."})
            return
        origin = self.headers.get("Origin")
        host = self.headers["Host"]
        token = self.headers.get("X-Workout-Token", "")
        if (origin != f"http://{host}"
                or not token.isascii() or not secrets.compare_digest(token, self.server.token)):
            self.send_json(403, {"error": "Request not authorized. Refresh the page and try again."})
            return
        if self.path != "/api/workouts":
            self.send_json(404, {"error": "Not found."})
            return
        if self.headers.get_content_type() != "application/json":
            self.send_json(415, {"error": "Expected JSON."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 16384:
                raise ValueError("Invalid request size.")
            entry = ManualWorkout.model_validate_json(self.rfile.read(length))
            if not entry.exercise.strip():
                raise ValueError("Exercise must not be blank.")
        except ValidationError as error:
            messages = [f"{'.'.join(map(str, item['loc']))}: {item['msg']}" for item in error.errors()]
            self.send_json(400, {"error": "; ".join(messages)})
            return
        except ValueError as error:
            self.send_json(400, {"error": str(error)})
            return
        workout = Workout(
            date=entry.date.isoformat(), exercise=entry.exercise.strip(),
            sets=entry.sets, reps=entry.reps, weight_kg=entry.weight_kg,
            rpe=entry.rpe, notes=entry.notes,
        )
        if not self.server.logger.log_workout(workout):
            self.send_json(500, {"error": "Could not save your workout. Check the terminal for details."})
            return
        self.send_json(201, {"message": "Workout saved."})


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
