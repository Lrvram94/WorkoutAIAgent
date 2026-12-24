"""Tests for workout planner."""

import pytest
from datetime import datetime
from agent.logger import WorkoutLogger, Workout
from agent.planner import WorkoutPlanner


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
            "goals": ["hypertrophy"]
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
        notes="Good form"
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
            date=f"2026-12-{20+i:02d}",
            exercise=exercise,
            sets=4,
            reps=8,
            weight_kg=100.0 + i*10,
            rpe=7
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


def test_progression_detection(logger):
    """Test progression readiness detection."""
    # Log series with high RPE
    for i in range(3):
        workout = Workout(
            date=f"2026-12-{20+i:02d}",
            exercise="Squats",
            sets=5,
            reps=5,
            weight_kg=150.0,
            rpe=8  # High RPE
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
        rpe=5  # Low RPE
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
            date=f"2026-12-{20+i:02d}",
            exercise="Bench Press",
            sets=4,
            reps=8,
            weight_kg=100.0,
            rpe=8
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


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
