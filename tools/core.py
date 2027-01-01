"""Tools for workout logging and data retrieval."""

from agent.config import DataConfig, load_config
from agent.logger import Workout
from agent.sqlite_logger import create_logger
from datetime import datetime
from typing import List, Dict, Any


def get_history(exercise: str = None, limit: int = 10) -> List[Dict[str, Any]]:
    """Fetch recent workout history.

    Args:
        exercise: Filter to specific exercise (optional)
        limit: Number of records to return

    Returns:
        List of workout records
    """
    logger = create_logger(load_config().data)

    if exercise:
        workouts = logger.get_exercise_history(exercise, limit=limit)
    else:
        workouts = logger.get_history(days=30)[:limit]

    return [
        {
            "date": w.date,
            "exercise": w.exercise,
            "sets": w.sets,
            "reps": w.reps,
            "weight_kg": w.weight_kg,
            "rpe": w.rpe,
            "notes": w.notes,
        }
        for w in workouts
    ]


def save_workout(
    exercise: str, sets: int, reps: int, weight_kg: float, rpe: int = 7, notes: str = ""
) -> bool:
    """Log a new workout.

    Args:
        exercise: Exercise name
        sets: Number of sets
        reps: Reps per set
        weight_kg: Weight in kg
        rpe: Perceived exertion (1-10)
        notes: Additional notes

    Returns:
        True if successful
    """
    logger = create_logger(load_config().data)

    workout = Workout(
        date=datetime.now().strftime("%Y-%m-%d %H:%M"),
        exercise=exercise,
        sets=sets,
        reps=reps,
        weight_kg=weight_kg,
        rpe=rpe,
        notes=notes,
    )

    return logger.log_workout(workout)


def build_plan(config: Dict[str, Any]) -> str:
    """Generate next week's workout plan.

    Args:
        config: Athlete configuration

    Returns:
        Formatted plan as string
    """
    from agent.planner import WorkoutPlanner

    logger = create_logger(DataConfig.model_validate(config.get("data", {})))
    planner = WorkoutPlanner(logger, config)

    days = planner.build_week()
    return planner.format_plan(days)


def should_progress(exercise: str) -> bool:
    """Check if an exercise is ready for progression.

    Args:
        exercise: Exercise name

    Returns:
        True if ready to increase weight/reps
    """
    logger = create_logger(load_config().data)
    return logger.should_progress(exercise)
