"""SQLite workout storage with a one-time import from the legacy CSV."""

import csv
import hashlib
import io
import json
import sqlite3
import uuid
from contextlib import closing, contextmanager
from pathlib import Path

from agent.config import DataConfig
from agent.logger import HistoryChangedError, Workout, WorkoutLogger, _file_lock
from agent.validation import parse_backup


DEFAULT_FIELDS = ["date", "exercise", "sets", "reps", "weight_kg", "rpe", "notes"]


class SQLiteWorkoutLogger(WorkoutLogger):
    def __init__(self, db_path: str, csv_path: str):
        self.db_path = Path(db_path)
        self.csv_path = Path(csv_path)
        if self.db_path.resolve() == self.csv_path.resolve():
            raise ValueError("The SQLite database and legacy CSV must be different files.")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _transaction(self, write=False):
        with closing(sqlite3.connect(str(self.db_path), timeout=10)) as connection:
            connection.row_factory = sqlite3.Row
            with connection:
                connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                yield connection

    def _initialize(self):
        with self._transaction(write=True) as db:
            tables = {
                row["name"]
                for row in db.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
                )
            }
            if tables:
                version = db.execute("PRAGMA user_version").fetchone()[0]
                if tables != {"workouts", "workout_metadata"} or version != 1:
                    raise ValueError("The SQLite file is not a supported workout database.")
                if db.execute("SELECT COUNT(*) FROM workout_metadata").fetchone()[0] != 1:
                    raise ValueError("The workout database metadata is invalid.")
                return

            fields, rows = DEFAULT_FIELDS, []
            if self.csv_path.exists():
                with _file_lock(self.csv_path):
                    fields, rows = parse_backup(self.csv_path.read_bytes())

            db.execute(
                "CREATE TABLE workout_metadata "
                "(id INTEGER PRIMARY KEY CHECK(id = 1), identity TEXT NOT NULL, "
                "version INTEGER NOT NULL, fields TEXT NOT NULL)"
            )
            db.execute(
                "CREATE TABLE workouts "
                "(id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT NOT NULL, "
                "exercise TEXT NOT NULL, data TEXT NOT NULL)"
            )
            db.execute(
                "INSERT INTO workout_metadata VALUES (1, ?, 0, ?)",
                (uuid.uuid4().hex, json.dumps(fields, ensure_ascii=False)),
            )
            for operation in ("INSERT", "UPDATE", "DELETE"):
                db.execute(
                    f"CREATE TRIGGER workouts_{operation.lower()} AFTER {operation} ON workouts "
                    "BEGIN UPDATE workout_metadata SET version = version + 1 WHERE id = 1; END"
                )
            for row in rows:
                self._insert(db, row)
            db.execute("PRAGMA user_version = 1")

    @staticmethod
    def _insert(db, row):
        db.execute(
            "INSERT INTO workouts (date, exercise, data) VALUES (?, ?, ?)",
            (row["date"], row["exercise"], json.dumps(row, ensure_ascii=False)),
        )

    @staticmethod
    def _revision(db):
        meta = db.execute("SELECT identity, version FROM workout_metadata WHERE id = 1").fetchone()
        return hashlib.sha256(f"{meta['identity']}:{meta['version']}".encode("utf-8")).hexdigest()

    @staticmethod
    def _workout(row):
        return Workout(
            date=row["date"],
            exercise=row["exercise"],
            sets=int(row["sets"]),
            reps=int(row["reps"]),
            weight_kg=float(row["weight_kg"]),
            rpe=int(row["rpe"]),
            notes=row["notes"],
        )

    def log_workout(self, workout: Workout) -> bool:
        row = {key: str(value) for key, value in workout.to_dict().items()}
        with self._transaction(write=True) as db:
            self._insert(db, row)
        return True

    def get_indexed_history(self):
        with self._transaction() as db:
            revision = self._revision(db)
            rows = db.execute(
                "SELECT id, data FROM workouts ORDER BY date DESC, id DESC"
            ).fetchall()
        history = [
            {"index": row["id"], **self._workout(json.loads(row["data"])).to_dict()} for row in rows
        ]
        return revision, history

    def get_history(self, days: int = 30, exercise: str = None):
        _, history = self.get_indexed_history()
        if exercise:
            history = [row for row in history if row["exercise"].lower() == exercise.lower()]
        return [
            Workout(
                date=row["date"],
                exercise=row["exercise"],
                sets=row["sets"],
                reps=row["reps"],
                weight_kg=row["weight_kg"],
                rpe=row["rpe"],
                notes=row["notes"],
            )
            for row in history[:days]
        ]

    def change_workout(self, index: int, revision: str, workout: Workout = None):
        with self._transaction(write=True) as db:
            if self._revision(db) != revision:
                raise HistoryChangedError("Workout history changed. Refresh and try again.")
            existing = db.execute("SELECT data FROM workouts WHERE id = ?", (index,)).fetchone()
            if existing is None:
                raise ValueError("Workout entry does not exist.")
            if workout is None:
                db.execute("DELETE FROM workouts WHERE id = ?", (index,))
            else:
                row = json.loads(existing["data"])
                row.update({key: str(value) for key, value in workout.to_dict().items()})
                db.execute(
                    "UPDATE workouts SET date = ?, exercise = ?, data = ? WHERE id = ?",
                    (row["date"], row["exercise"], json.dumps(row, ensure_ascii=False), index),
                )

    def backup(self):
        with self._transaction() as db:
            meta = db.execute("SELECT fields FROM workout_metadata WHERE id = 1").fetchone()
            fields = json.loads(meta["fields"])
            rows = db.execute("SELECT data FROM workouts ORDER BY id").fetchall()
        output = io.StringIO(newline="")
        writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(json.loads(row["data"]) for row in rows)
        return output.getvalue().encode("utf-8")

    def restore(self, content: bytes, revision: str):
        fields, rows = parse_backup(content)
        with self._transaction(write=True) as db:
            if self._revision(db) != revision:
                raise HistoryChangedError("Workout history changed. Refresh and try again.")
            db.execute("DELETE FROM workouts")
            db.execute(
                "UPDATE workout_metadata SET fields = ?, version = version + 1 WHERE id = 1",
                (json.dumps(fields, ensure_ascii=False),),
            )
            for row in rows:
                self._insert(db, row)


def create_logger(data: DataConfig) -> SQLiteWorkoutLogger:
    if data.source not in ("sqlite", "csv"):
        raise ValueError("Only SQLite storage is currently supported.")
    csv_path = Path(data.csv_path)
    db_path = Path(data.sqlite_path) if data.sqlite_path else csv_path.with_suffix(".sqlite3")
    return SQLiteWorkoutLogger(str(db_path), str(csv_path))
