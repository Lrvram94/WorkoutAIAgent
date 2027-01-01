"""Validation shared by workout input and CSV migration."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from agent.logger import Workout, WorkoutLogger


class ManualWorkout(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date: date
    exercise: str = Field(min_length=1, strict=True)
    sets: int = Field(gt=0, strict=True)
    reps: int = Field(gt=0, strict=True)
    weight_kg: float = Field(ge=0, strict=True, allow_inf_nan=False)
    rpe: int = Field(ge=1, le=10, strict=True)
    notes: str = Field(strict=True)


class BackupWorkout(ManualWorkout):
    rpe: int = Field(ge=0, le=10, strict=True)


def workout_from_entry(entry: ManualWorkout) -> Workout:
    if not entry.exercise.strip():
        raise ValueError("Exercise must not be blank.")
    return Workout(
        date=entry.date.isoformat(),
        exercise=entry.exercise.strip(),
        sets=entry.sets,
        reps=entry.reps,
        weight_kg=entry.weight_kg,
        rpe=entry.rpe,
        notes=entry.notes,
    )


def parse_backup(content: bytes):
    fields, rows = WorkoutLogger.parse_csv(content)
    for number, row in enumerate(rows, start=2):
        try:
            raw_date = row["date"]
            parsed_date = date.fromisoformat(raw_date[:10])
            if parsed_date.isoformat() != raw_date[:10]:
                raise ValueError("Date must use YYYY-MM-DD.")
            if len(raw_date) > 10:
                datetime.fromisoformat(raw_date)
            entry = BackupWorkout(
                date=parsed_date,
                exercise=row["exercise"],
                sets=int(row["sets"]),
                reps=int(row["reps"]),
                weight_kg=float(row["weight_kg"]),
                rpe=int(row["rpe"]),
                notes=row["notes"],
            )
            workout_from_entry(entry)
        except (ValueError, ValidationError) as error:
            raise ValueError(f"Invalid workout on CSV row {number}: {error}") from error
    return fields, rows
