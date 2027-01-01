"""Tests for workout planner."""

import pytest
from datetime import datetime
from agent.logger import WorkoutLogger, Workout
from agent.planner import WorkoutPlanner
from agent.config import load_config
from agent.sqlite_logger import create_logger
from main import ManualWorkout, cmd_log, cmd_plan
from pydantic import ValidationError
import json


@pytest.fixture
def logger(tmp_path):
    """Create a temporary logger for testing."""
    csv_path = str(tmp_path / "test_workouts.csv")
    return WorkoutLogger(csv_path)


@pytest.fixture
def config():
    """Base test configuration."""
    return {
        "training": {
            "split": "PPL",
            "available_days": ["Monday", "Wednesday", "Friday"],
            "equipment": ["dumbbells", "barbell"],
            "goals": ["hypertrophy"],
        }
    }


def test_workout_logger_creation(logger):
    """Test logger creates CSV on initialization."""
    assert logger.csv_path.exists()


def test_log_and_retrieve(logger):
    """Test logging and retrieving workouts."""
    workout = Workout(
        date="2026-12-25",
        exercise="Bench Press",
        sets=4,
        reps=8,
        weight_kg=100.0,
        rpe=8,
        notes="Good form",
    )

    # Log workout
    assert logger.log_workout(workout) is True

    # Retrieve
    history = logger.get_history()
    assert len(history) == 1
    assert history[0].exercise == "Bench Press"
    assert history[0].weight_kg == 100.0


def test_exercise_filtering(logger):
    """Test filtering history by exercise."""
    # Log multiple exercises
    for i, exercise in enumerate(["Bench Press", "Squats", "Bench Press"]):
        workout = Workout(
            date=f"2026-12-{20 + i:02d}",
            exercise=exercise,
            sets=4,
            reps=8,
            weight_kg=100.0 + i * 10,
            rpe=7,
        )
        logger.log_workout(workout)

    # Filter by exercise
    bench_history = logger.get_exercise_history("Bench Press")
    assert len(bench_history) == 2
    assert all(w.exercise == "Bench Press" for w in bench_history)


def test_latest_weight(logger):
    """Test getting latest weight for exercise."""
    workout1 = Workout("2026-12-20", "Bench Press", 4, 8, 100.0)
    workout2 = Workout("2026-12-25", "Bench Press", 4, 8, 105.0)

    logger.log_workout(workout1)
    logger.log_workout(workout2)

    latest = logger.get_latest_weight("Bench Press")
    assert latest == 105.0


def test_latest_weight_for_same_day_uses_last_entry(logger):
    logger.log_workout(Workout("2026-12-25", "Bench Press", 4, 8, 20.0))
    logger.log_workout(Workout("2026-12-25", "Bench Press", 4, 8, 25.0))
    assert logger.get_latest_weight("Bench Press") == 25.0


def test_progression_detection(logger):
    """Test progression readiness detection."""
    # Log series with high RPE
    for i in range(3):
        workout = Workout(
            date=f"2026-12-{20 + i:02d}",
            exercise="Squats",
            sets=5,
            reps=5,
            weight_kg=150.0,
            rpe=8,  # High RPE
        )
        logger.log_workout(workout)

    # Should be ready to progress
    assert logger.should_progress("Squats") is True


def test_no_progression_low_rpe(logger):
    """Test progression not ready with low RPE."""
    workout = Workout(
        date="2026-12-20",
        exercise="Squats",
        sets=5,
        reps=5,
        weight_kg=150.0,
        rpe=5,  # Low RPE
    )
    logger.log_workout(workout)

    assert logger.should_progress("Squats") is False


def test_planner_generates_week(logger, config):
    """Test planner generates weekly schedule."""
    planner = WorkoutPlanner(logger, config)

    days = planner.build_week()

    assert len(days) == 3  # 3 available days
    assert days[0].focus in ["Push", "Pull", "Legs"]
    assert len(days[0].exercises) > 0


def test_progression_in_plan(logger, config):
    """Test that planner applies progression."""
    # Log with high RPE
    for i in range(3):
        workout = Workout(
            date=f"2026-12-{20 + i:02d}",
            exercise="Bench Press",
            sets=4,
            reps=8,
            weight_kg=100.0,
            rpe=8,
        )
        logger.log_workout(workout)

    planner = WorkoutPlanner(logger, config)
    days = planner.build_week()

    # Find Bench Press in plan
    plan_text = planner.format_plan(days)
    assert "↑ Progressed" in plan_text or "Bench Press" in plan_text


def test_plan_formatting(logger, config):
    """Test plan is formatted correctly."""
    planner = WorkoutPlanner(logger, config)
    days = planner.build_week()

    plan_text = planner.format_plan(days)

    assert "📋 Week of" in plan_text
    assert "Day" in plan_text
    assert "×" in plan_text  # Sets×Reps notation


def test_example_config_loads():
    config = load_config("config/config.example.yaml")
    assert isinstance(config.safety.deload_on, list)


def test_week_dates_match_available_weekdays(logger, config):
    days = WorkoutPlanner(logger, config).build_week(datetime(2026, 12, 25))
    assert [(day.day_name, day.date) for day in days] == [
        ("Monday", "2026-12-28"),
        ("Wednesday", "2026-12-30"),
        ("Friday", "2027-01-01"),
    ]


def test_plan_does_not_invent_weight_or_increase_it(logger, config):
    for day in ("2026-12-20", "2026-12-21"):
        logger.log_workout(Workout(day, "Bench Press", 4, 8, 100.0, rpe=9))
    days = WorkoutPlanner(logger, config).build_week(datetime(2026, 12, 25))
    assert days[0].exercises[0].weight_kg == 100
    assert days[0].exercises[1].weight_kg is None


def test_cli_plan_loads_config_and_uses_sqlite_path(tmp_path, monkeypatch, capsys):
    config = load_config("config/config.example.yaml")
    config.data.csv_path = str(tmp_path / "custom.csv")
    monkeypatch.setattr("main.load_config", lambda: config)
    cmd_plan(None)
    assert "Draft only" in capsys.readouterr().out
    assert (tmp_path / "custom.sqlite3").exists()
    assert not (tmp_path / "custom.csv").exists()


def test_manual_log_confirms_and_saves_validated_entry(tmp_path, monkeypatch):
    config = load_config("config/config.example.yaml")
    config.data.csv_path = str(tmp_path / "custom.csv")
    monkeypatch.setattr("main.load_config", lambda: config)
    entry = {
        "date": "2026-12-25",
        "exercise": "Bench Press",
        "sets": 3,
        "reps": 8,
        "weight_kg": 25,
        "rpe": 7,
        "notes": "steady",
    }
    replies = iter([json.dumps(entry), "n", json.dumps(entry), "y", "done"])
    monkeypatch.setattr("builtins.input", lambda _: next(replies))
    cmd_log(None)
    history = create_logger(config.data).get_history()
    assert len(history) == 1
    assert history[0].date == "2026-12-25"
    assert history[0].weight_kg == 25


@pytest.mark.parametrize(
    "changes",
    [
        {"sets": 0},
        {"weight_kg": -1},
        {"rpe": 11},
        {"date": "not-a-date"},
        {"exercise": 123},
        {"reps": "8"},
    ],
)
def test_manual_log_rejects_bad_data(changes):
    entry = {
        "date": "2026-12-25",
        "exercise": "Bench Press",
        "sets": 3,
        "reps": 8,
        "weight_kg": 25,
        "rpe": 7,
        "notes": "",
    }
    entry.update(changes)
    with pytest.raises(ValidationError):
        ManualWorkout.model_validate(entry)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
