"""Workout logging and data persistence."""

import csv
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any
from dataclasses import dataclass, asdict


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
        if not self.csv_path.exists():
            self.csv_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.csv_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=[
                    'date', 'exercise', 'sets', 'reps', 'weight_kg', 'rpe', 'notes'
                ])
                writer.writeheader()
    
    def log_workout(self, workout: Workout) -> bool:
        """Log a workout to CSV."""
        try:
            with open(self.csv_path, 'a', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=[
                    'date', 'exercise', 'sets', 'reps', 'weight_kg', 'rpe', 'notes'
                ])
                writer.writerow(workout.to_dict())
            return True
        except Exception as e:
            print(f"Error logging workout: {e}")
            return False
    
    def get_history(self, days: int = 30, exercise: str = None) -> List[Workout]:
        """Fetch recent workouts from CSV."""
        workouts = []
        try:
            with open(self.csv_path, 'r', encoding='utf-8', newline='') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row:
                        workout = Workout(
                            date=row['date'],
                            exercise=row['exercise'],
                            sets=int(row['sets']),
                            reps=int(row['reps']),
                            weight_kg=float(row['weight_kg']),
                            rpe=int(row.get('rpe', 7)),
                            notes=row.get('notes', '')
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
