"""Command-line interface for workout logging and planning."""

import argparse
import json
import sys
from datetime import date

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from agent.config import load_config
from agent.logger import Workout, WorkoutLogger
from tools.core import build_plan


class ManualWorkout(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date: date
    exercise: str = Field(min_length=1, strict=True)
    sets: int = Field(gt=0, strict=True)
    reps: int = Field(gt=0, strict=True)
    weight_kg: float = Field(ge=0, strict=True, allow_inf_nan=False)
    rpe: int = Field(ge=1, le=10, strict=True)
    notes: str = Field(strict=True)


def get_logger() -> WorkoutLogger:
    config = load_config()
    if config.data.source != "csv":
        raise ValueError("Only CSV storage is currently supported; set data.source to csv.")
    return WorkoutLogger(config.data.csv_path)


def cmd_log(args):
    logger = get_logger()
    print("Paste one single-line JSON workout, or type done.")
    print('Required: date, exercise, sets, reps, weight_kg, rpe, notes.')
    print("Review Claude's output before saving. For pain or injury, consult a healthcare professional.")
    while True:
        entry = input("> ").strip()
        if entry.lower() == "done":
            return
        if not entry:
            continue
        try:
            parsed = ManualWorkout.model_validate_json(entry)
            if not parsed.exercise.strip():
                raise ValueError("Exercise must not be blank.")
        except (ValidationError, ValueError) as error:
            print(f"Invalid workout; nothing saved: {error}")
            continue

        print(json.dumps(parsed.model_dump(mode="json"), ensure_ascii=False))
        if input("Save this entry? [y/N] ").strip().lower() != "y":
            print("Not saved.")
            continue
        workout = Workout(
            date=parsed.date.isoformat(),
            exercise=parsed.exercise.strip(),
            sets=parsed.sets,
            reps=parsed.reps,
            weight_kg=parsed.weight_kg,
            rpe=parsed.rpe,
            notes=parsed.notes,
        )
        if logger.log_workout(workout):
            print("Saved.")
        else:
            raise RuntimeError("Could not save workout.")


def cmd_plan(args):
    config = load_config()
    if config.data.source != "csv":
        raise ValueError("Only CSV storage is currently supported; set data.source to csv.")
    print(build_plan(config.model_dump()))


def cmd_history(args):
    logger = get_logger()
    workouts = (logger.get_exercise_history(args.exercise, limit=args.limit)
                if args.exercise else logger.get_history(days=args.limit))
    if not workouts:
        print("No workouts found.")
        return
    for workout in workouts:
        print(f"{workout.date} | {workout.exercise}: {workout.sets}x{workout.reps} "
              f"@ {workout.weight_kg}kg | RPE {workout.rpe}")
        if workout.notes:
            print(f"  Notes: {workout.notes}")


def cmd_progress(args):
    logger = get_logger()
    workouts = logger.get_exercise_history(args.exercise, limit=5)
    if not workouts:
        print(f"No history for {args.exercise}.")
        return
    for workout in workouts:
        print(f"{workout.date} | {workout.sets}x{workout.reps} "
              f"@ {workout.weight_kg}kg | RPE {workout.rpe}")
    print("Automatic progression is disabled. Review changes with a qualified trainer.")


def main():
    parser = argparse.ArgumentParser(description="Workout AI Agent")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("log", help="Paste a structured workout")
    subparsers.add_parser("plan", help="Show a draft of next week's plan")
    history = subparsers.add_parser("history", help="Show logged workouts")
    history.add_argument("--exercise")
    history.add_argument("--limit", type=int, default=10)
    progress = subparsers.add_parser("progress", help="Review exercise history")
    progress.add_argument("exercise")
    args = parser.parse_args()
    try:
        {"log": cmd_log, "plan": cmd_plan, "history": cmd_history, "progress": cmd_progress}[args.command](args)
    except (FileNotFoundError, ValidationError, ValueError, RuntimeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
