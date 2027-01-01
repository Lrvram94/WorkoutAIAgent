"""Workout logging and data persistence."""

import csv
import hashlib
import io
import os
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import List, Dict, Any
from dataclasses import dataclass, asdict


@contextmanager
def _file_lock(path: Path):
    """Coordinate writers using this application without changing the CSV format."""
    lock_path = path.with_name(path.name + ".lock")
    with open(lock_path, "a+b") as lock:
        lock.seek(0, os.SEEK_END)
        if lock.tell() == 0:
            lock.write(b"\0")
            lock.flush()
        lock.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            lock.seek(0)
            if os.name == "nt":
                msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


class HistoryChangedError(Exception):
    """The CSV changed since a workout was selected."""


@dataclass
class Workout:
    """A single workout session."""

    date: str
    exercise: str
    sets: int
    reps: int
    weight_kg: float
    notes: str = ""
    rpe: int = 7  # Rate of Perceived Exertion (0-10)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class WorkoutLogger:
    """Manages workout log persistence (CSV or Sheets)."""

    def __init__(self, csv_path: str = "data/workout_log.csv"):
        self.csv_path = Path(csv_path)
        self._ensure_csv_exists()

    def _ensure_csv_exists(self):
        """Create CSV file with headers if it doesn't exist."""
        self.csv_path.parent.mkdir(parents=True, exist_ok=True)
        with _file_lock(self.csv_path):
            if not self.csv_path.exists():
                with open(self.csv_path, "w", newline="", encoding="utf-8") as f:
                    writer = csv.DictWriter(
                        f,
                        fieldnames=[
                            "date",
                            "exercise",
                            "sets",
                            "reps",
                            "weight_kg",
                            "rpe",
                            "notes",
                        ],
                    )
                    writer.writeheader()

    def log_workout(self, workout: Workout) -> bool:
        """Log a workout to CSV."""
        try:
            with _file_lock(self.csv_path):
                _, fields, _ = self._read_snapshot()
                with open(self.csv_path, "a", newline="", encoding="utf-8") as f:
                    writer = csv.DictWriter(f, fieldnames=fields)
                    writer.writerow(workout.to_dict())
            return True
        except Exception as e:
            print(f"Error logging workout: {e}")
            return False

    def _read_snapshot(self):
        content = self.csv_path.read_bytes()
        fields, rows = self.parse_csv(content)
        return hashlib.sha256(content).hexdigest(), fields, rows

    @staticmethod
    def parse_csv(content: bytes):
        reader = csv.DictReader(io.StringIO(content.decode("utf-8"), newline=""), strict=True)
        fields = reader.fieldnames
        required = {"date", "exercise", "sets", "reps", "weight_kg", "rpe", "notes"}
        if not fields or len(fields) != len(set(fields)) or not required.issubset(fields):
            raise ValueError("Workout CSV has invalid column headers.")
        rows = list(reader)
        if any(None in row or any(value is None for value in row.values()) for row in rows):
            raise ValueError("Workout CSV contains a malformed row; no changes were made.")
        return fields, rows

    def backup(self):
        with _file_lock(self.csv_path):
            return self.csv_path.read_bytes()

    def _replace(self, content: bytes, revision: str):
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="wb",
                dir=self.csv_path.parent,
                prefix=".workout-edit-",
                suffix=".tmp",
                delete=False,
            ) as output:
                temporary = Path(output.name)
                output.write(content)
                output.flush()
                os.fsync(output.fileno())
            shutil.copymode(self.csv_path, temporary)
            if hashlib.sha256(self.csv_path.read_bytes()).hexdigest() != revision:
                raise HistoryChangedError("Workout history changed. Refresh and try again.")
            os.replace(temporary, self.csv_path)
        finally:
            if temporary is not None and temporary.exists():
                temporary.unlink()

    def restore(self, content: bytes, revision: str):
        with _file_lock(self.csv_path):
            current = hashlib.sha256(self.csv_path.read_bytes()).hexdigest()
            if current != revision:
                raise HistoryChangedError("Workout history changed. Refresh and try again.")
            self._replace(content, revision)

    def get_indexed_history(self):
        """Return a consistent snapshot with indices for safe edits."""
        with _file_lock(self.csv_path):
            revision, _, rows = self._read_snapshot()
        history = []
        for index, row in enumerate(rows):
            workout = Workout(
                date=row["date"],
                exercise=row["exercise"],
                sets=int(row["sets"]),
                reps=int(row["reps"]),
                weight_kg=float(row["weight_kg"]),
                rpe=int(row["rpe"]),
                notes=row["notes"],
            )
            history.append({"index": index, **workout.to_dict()})
        history.reverse()
        history.sort(key=lambda item: item["date"], reverse=True)
        return revision, history

    def change_workout(self, index: int, revision: str, workout: Workout = None):
        """Replace or delete one row if the original snapshot is still current."""
        with _file_lock(self.csv_path):
            current, fields, rows = self._read_snapshot()
            if current != revision:
                raise HistoryChangedError("Workout history changed. Refresh and try again.")
            if index < 0 or index >= len(rows):
                raise ValueError("Workout entry does not exist.")
            if workout is None:
                del rows[index]
            else:
                rows[index].update(workout.to_dict())
            output = io.StringIO(newline="")
            writer = csv.DictWriter(output, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
            self._replace(output.getvalue().encode("utf-8"), revision)

    def get_history(self, days: int = 30, exercise: str = None) -> List[Workout]:
        """Fetch recent workouts from CSV."""
        workouts = []
        try:
            with open(self.csv_path, "r", encoding="utf-8", newline="") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row:
                        workout = Workout(
                            date=row["date"],
                            exercise=row["exercise"],
                            sets=int(row["sets"]),
                            reps=int(row["reps"]),
                            weight_kg=float(row["weight_kg"]),
                            rpe=int(row.get("rpe", 7)),
                            notes=row.get("notes", ""),
                        )

                        # Filter by exercise if specified
                        if exercise and workout.exercise.lower() != exercise.lower():
                            continue

                        workouts.append(workout)
        except FileNotFoundError:
            return []

        # Preserve the latest appended entry first when dates match.
        workouts.reverse()
        workouts.sort(key=lambda w: w.date, reverse=True)
        return workouts[:days]

    def get_exercise_history(self, exercise: str, limit: int = 10) -> List[Workout]:
        """Get history for a specific exercise."""
        return self.get_history(days=999, exercise=exercise)[:limit]

    def get_latest_weight(self, exercise: str) -> float:
        """Get the most recent weight used for an exercise."""
        history = self.get_exercise_history(exercise, limit=1)
        return history[0].weight_kg if history else None

    def should_progress(self, exercise: str, threshold_rpe: int = 8) -> bool:
        """Check if exercise is ready for progression.

        Rules:
        - Last 2-3 sessions at RPE >= threshold_rpe
        - 2+ sessions in the last 2 weeks
        """
        history = self.get_exercise_history(exercise, limit=5)

        if len(history) < 2:
            return False

        # Check if last sessions were high RPE
        high_rpe_count = sum(1 for w in history[:3] if w.rpe >= threshold_rpe)

        return high_rpe_count >= 2
