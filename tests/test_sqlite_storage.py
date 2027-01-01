import csv
import io
import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from agent.config import DataConfig
from agent.config import load_config
from agent.logger import HistoryChangedError, Workout
from agent.sqlite_logger import SQLiteWorkoutLogger, create_logger
from tools import core


LEGACY_CSV = (
    "date,exercise,sets,reps,weight_kg,rpe,notes,extra\r\n"
    '2026-12-24 08:30,Bench Press,3,8,25.00,0,"steady, good",keep\r\n'
    "2026-12-25,Squats,4,10,40,7,,second\r\n"
)


def test_legacy_config_migrates_once_and_preserves_original_csv(tmp_path):
    source = tmp_path / "workouts.csv"
    original = LEGACY_CSV.encode("utf-8")
    source.write_bytes(original)
    config = DataConfig(source="csv", csv_path=str(source))

    logger = create_logger(config)
    assert logger.db_path == tmp_path / "workouts.sqlite3"
    assert source.read_bytes() == original
    assert [row.exercise for row in logger.get_history()] == ["Squats", "Bench Press"]
    exported = list(csv.DictReader(io.StringIO(logger.backup().decode("utf-8"))))
    assert exported[0]["weight_kg"] == "25.00"
    assert exported[0]["date"] == "2026-12-24 08:30"
    assert exported[0]["notes"] == "steady, good"
    assert exported[0]["extra"] == "keep"

    logger.log_workout(Workout("2026-12-26", "Rows", 3, 8, 30))
    source.write_bytes(original + b"2026-12-27,Curls,3,8,10,7,stale csv,new\r\n")
    restarted = create_logger(config)
    assert [row.exercise for row in restarted.get_history()] == ["Rows", "Squats", "Bench Press"]


def test_first_start_without_csv_creates_empty_database(tmp_path):
    source = tmp_path / "missing.csv"
    logger = create_logger(DataConfig(csv_path=str(source)))
    assert logger.db_path.exists()
    assert not source.exists()
    assert logger.get_history() == []
    assert logger.backup().startswith(b"date,exercise,sets,reps,weight_kg,rpe,notes")


def test_invalid_migration_keeps_csv_and_retries_after_correction(tmp_path):
    source = tmp_path / "workouts.csv"
    invalid = b"date,exercise\n2026-12-25,Squats\n"
    source.write_bytes(invalid)
    config = DataConfig(csv_path=str(source))
    with pytest.raises(ValueError, match="headers"):
        create_logger(config)
    assert source.read_bytes() == invalid
    source.write_text(LEGACY_CSV, encoding="utf-8", newline="")
    assert len(create_logger(config).get_history()) == 2


def test_interrupted_migration_rolls_back_and_can_retry(tmp_path, monkeypatch):
    source = tmp_path / "workouts.csv"
    source.write_bytes(LEGACY_CSV.encode("utf-8"))
    config = DataConfig(csv_path=str(source))
    insert = SQLiteWorkoutLogger._insert
    calls = []

    def fail_second(db, row):
        calls.append(row)
        if len(calls) == 2:
            raise sqlite3.OperationalError("simulated failure")
        insert(db, row)

    with monkeypatch.context() as patch:
        patch.setattr(SQLiteWorkoutLogger, "_insert", staticmethod(fail_second))
        with pytest.raises(sqlite3.OperationalError, match="simulated failure"):
            create_logger(config)
    assert source.read_bytes() == LEGACY_CSV.encode("utf-8")
    assert len(create_logger(config).get_history()) == 2


def test_concurrent_first_starts_do_not_duplicate_import(tmp_path):
    source = tmp_path / "workouts.csv"
    source.write_bytes(LEGACY_CSV.encode("utf-8"))
    config = DataConfig(csv_path=str(source))
    barrier = threading.Barrier(2)

    def start():
        barrier.wait()
        return create_logger(config).get_history()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: start(), range(2)))
    assert [len(result) for result in results] == [2, 2]
    assert len(create_logger(config).get_history()) == 2


def test_stale_writes_are_rejected_across_database_instances(tmp_path):
    config = DataConfig(csv_path=str(tmp_path / "workouts.csv"))
    first = create_logger(config)
    second = create_logger(config)
    first.log_workout(Workout("2026-12-25", "Squats", 3, 8, 30))
    revision, history = first.get_indexed_history()
    second.log_workout(Workout("2026-12-26", "Rows", 3, 8, 20))
    with pytest.raises(HistoryChangedError):
        first.change_workout(history[0]["index"], revision)
    with pytest.raises(HistoryChangedError):
        first.restore(first.backup(), revision)
    assert len(first.get_history()) == 2


def test_foreign_database_and_same_source_path_are_rejected(tmp_path):
    foreign = tmp_path / "foreign.sqlite3"
    with sqlite3.connect(foreign) as db:
        db.execute("CREATE TABLE unrelated (value TEXT)")
    with pytest.raises(ValueError, match="not a supported workout database"):
        create_logger(DataConfig(csv_path=str(tmp_path / "old.csv"), sqlite_path=str(foreign)))
    with pytest.raises(ValueError, match="different files"):
        create_logger(DataConfig(csv_path=str(foreign), sqlite_path=str(foreign)))


def test_tools_use_the_configured_database(tmp_path, monkeypatch):
    config = load_config("config/config.example.yaml")
    config.data.csv_path = str(tmp_path / "custom.csv")
    monkeypatch.setattr(core, "load_config", lambda: config)
    assert core.save_workout("Squats", 3, 8, 30)
    assert core.get_history()[0]["exercise"] == "Squats"
    assert create_logger(config.data).get_history()[0].weight_kg == 30
    assert not (tmp_path / "custom.csv").exists()
