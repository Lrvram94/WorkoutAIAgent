"""Workout planning and progression logic."""

from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from agent.logger import WorkoutLogger


@dataclass
class PlannedExercise:
    name: str
    sets: int
    reps: int
    weight_kg: Optional[float]
    notes: str = ""


@dataclass
class PlannedDay:
    day_name: str
    date: str
    focus: str
    exercises: List[PlannedExercise]


class WorkoutPlanner:
    """Generates weekly workout plans based on history and goals."""

    # Exercise groupings by training split
    SPLIT_TEMPLATES = {
        "PPL": {
            "Push": [
                "Bench Press",
                "Incline Dumbbell Press",
                "Overhead Press",
                "Lateral Raises",
                "Tricep Dips",
                "Tricep Rope Pushdown",
            ],
            "Pull": [
                "Barbell Rows",
                "Pull-ups",
                "Lat Pulldown",
                "Barbell Curls",
                "Face Pulls",
                "Reverse Flyes",
            ],
            "Legs": [
                "Squats",
                "Romanian Deadlifts",
                "Leg Press",
                "Leg Curls",
                "Leg Extensions",
                "Calf Raises",
            ],
        },
        "UL": {
            "Upper": [
                "Bench Press",
                "Barbell Rows",
                "Overhead Press",
                "Pull-ups",
                "Incline Dumbbell Press",
                "Barbell Curls",
            ],
            "Lower": [
                "Squats",
                "Deadlifts",
                "Leg Press",
                "Romanian Deadlifts",
                "Leg Curls",
                "Calf Raises",
            ],
        },
        "Full Body": {
            "Full": [
                "Squats",
                "Bench Press",
                "Barbell Rows",
                "Overhead Press",
                "Leg Curls",
                "Pull-ups",
            ]
        },
    }

    def __init__(self, logger: WorkoutLogger, config: Dict[str, Any]):
        self.logger = logger
        self.config = config
        self.split = config.get("training", {}).get("split", "PPL")
        self.available_days = config.get("training", {}).get("available_days", [])
        self.goals = config.get("training", {}).get("goals", ["hypertrophy"])
        if self.split not in self.SPLIT_TEMPLATES:
            raise ValueError(f"Unknown training split: {self.split}")
        weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        if not self.available_days or len(set(self.available_days)) != len(self.available_days):
            raise ValueError("Choose at least one training day without duplicates.")
        if any(day not in weekdays for day in self.available_days):
            raise ValueError("Training days must be full weekday names, e.g. Monday.")
        self.available_days = sorted(self.available_days, key=weekdays.index)

    def build_week(self, start_date: datetime = None) -> List[PlannedDay]:
        """Generate next week's workout plan."""
        if start_date is None:
            start_date = datetime.now()

        # Find next Monday
        days_ahead = 0 - start_date.weekday()
        if days_ahead <= 0:
            days_ahead += 7
        week_start = start_date + timedelta(days=days_ahead)

        planned_days = []
        focus_cycle = list(self.SPLIT_TEMPLATES.get(self.split, {}).keys())

        weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        for i, day_name in enumerate(self.available_days):
            current_date = week_start + timedelta(days=weekdays.index(day_name))
            focus = focus_cycle[i % len(focus_cycle)]

            exercises = self._plan_day(focus)
            planned_day = PlannedDay(
                day_name=day_name,
                date=current_date.strftime("%Y-%m-%d"),
                focus=focus,
                exercises=exercises,
            )
            planned_days.append(planned_day)

        return planned_days

    def _plan_day(self, focus: str) -> List[PlannedExercise]:
        """Plan exercises for a specific focus day."""
        exercises = []
        base_exercises = self.SPLIT_TEMPLATES[self.split].get(focus, [])

        for exercise_name in base_exercises[:4]:  # Limit to 4 main exercises per day
            latest_weight = self.logger.get_latest_weight(exercise_name)
            if "strength" in self.goals:
                sets, reps = 5, 5
            else:
                sets, reps = 4, 8

            exercise = PlannedExercise(
                name=exercise_name,
                sets=sets,
                reps=reps,
                weight_kg=latest_weight,
            )
            exercises.append(exercise)

        return exercises

    def format_plan(self, days: List[PlannedDay]) -> str:
        """Format plan as readable text."""
        output = []
        output.append(f"📋 Week of {days[0].date} – {days[-1].date}\n")
        output.append(
            "Draft only: equipment and recovery are not checked; review exercises and loads with a qualified trainer.\n"
        )

        for day in days:
            output.append(f"**{day.day_name}** ({day.date}): {day.focus} Day")
            for ex in day.exercises:
                prog_note = f" {ex.notes}" if ex.notes else ""
                weight = (
                    f"last logged: {ex.weight_kg}kg"
                    if ex.weight_kg is not None
                    else "no logged weight"
                )
                output.append(f"  • {ex.name}: {ex.sets}×{ex.reps} ({weight}){prog_note}")
            output.append("")

        return "\n".join(output)
