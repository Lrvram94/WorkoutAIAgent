# API Reference & Tool Signatures

## Tools (agent/tools/core.py)

### `get_history(exercise=None, limit=10) -> List[Dict]`
Fetch recent workout history.

**Parameters:**
- `exercise` (str, optional): Filter to specific exercise
- `limit` (int): Number of records to return (default: 10)

**Returns:**
```python
[
    {
        "date": "2026-12-25 10:30",
        "exercise": "Bench Press",
        "sets": 5,
        "reps": 5,
        "weight_kg": 100.0,
        "rpe": 8,
        "notes": "Good form"
    },
    ...
]
```

**Example:**
```python
from tools.core import get_history

# All recent workouts
all_workouts = get_history(limit=20)

# Specific exercise
bench_history = get_history(exercise="Bench Press", limit=5)
```

---

### `save_workout(exercise, sets, reps, weight_kg, rpe=7, notes="") -> bool`
Log a new workout to CSV.

**Parameters:**
- `exercise` (str, required): Exercise name
- `sets` (int, required): Number of sets
- `reps` (int, required): Reps per set
- `weight_kg` (float, required): Weight in kilograms
- `rpe` (int): Perceived Exertion 1-10 (default: 7)
- `notes` (str): Additional notes (default: "")

**Returns:**
- `True` if successful
- `False` if error

**Example:**
```python
from tools.core import save_workout

success = save_workout(
    exercise="Bench Press",
    sets=5,
    reps=5,
    weight_kg=100.0,
    rpe=8,
    notes="Good form, strong lockout"
)

if success:
    print("✅ Logged!")
else:
    print("❌ Error saving")
```

---

### `build_plan(config) -> str`
Generate next week's workout plan.

**Parameters:**
- `config` (Dict): Athlete configuration from `load_config().__dict__`

**Returns:**
- Formatted plan as string

**Example:**
```python
from tools.core import build_plan
from agent.config import load_config

config = load_config()
plan = build_plan(config.__dict__)
print(plan)
```

**Output:**
```
📋 Week of 2026-12-29 – 2027-01-04

Monday: Push Day
  • Bench Press: 5×5 @ 105kg ↑ Progressed
  • Incline DB: 4×8 @ 32kg
  ...
```

---

### `should_progress(exercise) -> bool`
Check if exercise is ready for progression.

**Parameters:**
- `exercise` (str): Exercise name

**Returns:**
- `True` if ready to increase weight
- `False` if not ready

**Example:**
```python
from tools.core import should_progress

if should_progress("Bench Press"):
    print("Ready to progress! +2.5kg")
else:
    print("Keep working at this weight")
```

---

## Classes & Models

### `Workout` (agent/logger.py)
Dataclass representing a single workout session.

**Attributes:**
- `date` (str): Date/time of workout
- `exercise` (str): Exercise name
- `sets` (int): Number of sets
- `reps` (int): Reps per set
- `weight_kg` (float): Weight in kg
- `notes` (str): Optional notes
- `rpe` (int): Perceived Exertion (1-10)

**Example:**
```python
from agent.logger import Workout

workout = Workout(
    date="2026-12-25 10:30",
    exercise="Bench Press",
    sets=5,
    reps=5,
    weight_kg=100.0,
    rpe=8,
    notes="Good form"
)
```

---

### `WorkoutLogger` (agent/logger.py)
Handles workout logging and CSV persistence.

**Constructor:**
```python
logger = WorkoutLogger(csv_path="data/workout_log.csv")
```

**Methods:**

#### `log_workout(workout: Workout) -> bool`
Log a workout to CSV.

#### `get_history(days=30, exercise=None) -> List[Workout]`
Fetch recent workouts from CSV.

#### `get_exercise_history(exercise: str, limit=10) -> List[Workout]`
Get history for specific exercise.

#### `get_latest_weight(exercise: str) -> float`
Get most recent weight used for exercise.

#### `should_progress(exercise: str, threshold_rpe=8) -> bool`
Check if exercise is ready for progression.

---

### `WorkoutPlanner` (agent/planner.py)
Generates weekly workout plans.

**Constructor:**
```python
from agent.planner import WorkoutPlanner

planner = WorkoutPlanner(logger, config)
```

**Attributes:**
- `SPLIT_TEMPLATES`: Dict of training splits (PPL, UL, Full Body)

**Methods:**

#### `build_week(start_date=None) -> List[PlannedDay]`
Generate next week's plan.

**Returns:**
```python
[
    PlannedDay(
        day_name="Monday",
        date="2026-12-29",
        focus="Push",
        exercises=[
            PlannedExercise(
                name="Bench Press",
                sets=5,
                reps=5,
                weight_kg=105.0,
                notes="↑ Progressed"
            ),
            ...
        ]
    ),
    ...
]
```

#### `format_plan(days: List[PlannedDay]) -> str`
Format plan as readable text.

---

### `WorkoutLLM` (agent/llm.py)
LLM integration for natural language processing.

**Constructor:**
```python
llm = WorkoutLLM(model="gpt-4", api_key="sk-...")
```

**Methods:**

#### `parse_workout_log(user_input: str) -> dict`
Parse natural language into structured workout data.

**Returns:**
```python
{
    "exercise": "Bench Press",
    "sets": 5,
    "reps": 5,
    "weight_kg": 100.0,
    "rpe": 8,
    "notes": "Good form"
}
```

#### `check_safety(user_input: str) -> Tuple[bool, str]`
Check for concerning keywords or patterns.

**Returns:**
```python
(is_safe: bool, concern: str)
```

#### `get_response(user_message: str) -> str`
Get conversational response from LLM.

---

### `Config` (agent/config.py)
Pydantic model for configuration validation.

**Fields:**
- `athlete: AthleteConfig`
- `training: TrainingConfig`
- `data: DataConfig`
- `llm: LLMConfig`
- `automation: AutomationConfig`
- `safety: SafetyConfig`

**Function:**
```python
config = load_config("config/config.yaml")
# Access fields:
print(config.athlete.name)
print(config.training.split)
```

---

## CLI Commands

### `python main.py log`
Interactive workout logging.

**Flow:**
1. Prompts user for workout input
2. Runs safety check
3. Parses with LLM
4. Saves to CSV
5. Repeats until "done"

---

### `python main.py plan`
Generate next week's plan.

**Flow:**
1. Loads config
2. Reads workout history
3. Generates plan with progression
4. Formats and prints

---

### `python main.py history [--exercise NAME] [--limit N]`
Show recent workouts.

**Options:**
- `--exercise`: Filter by exercise name
- `--limit`: Number of records (default: 10)

---

### `python main.py progress EXERCISE`
Check progression status for exercise.

**Example:**
```bash
python main.py progress "Bench Press"
```

**Output:**
```
📈 Bench Press Progress Check

2026-12-25 | 5×5 @ 100kg | RPE 8
2026-12-24 | 5×5 @ 100kg | RPE 8
2026-12-22 | 5×5 @ 100kg | RPE 7

✅ Ready to progress! Increase weight by 2.5kg
```

---

## Configuration Schema

**Example config.yaml:**
```yaml
athlete:
  name: "Alex"
  age: 28
  gender: "M"

training:
  available_days: ["Monday", "Wednesday", "Friday"]
  equipment: ["dumbbells", "barbell", "cable_machine"]
  split: "PPL"
  goals: ["strength", "hypertrophy"]
  estimated_1rm:
    bench_press: 100
    squat: 150

data:
  source: "csv"
  csv_path: "data/workout_log.csv"

llm:
  provider: "openai"
  model: "gpt-4"
  api_key_env: "OPENAI_API_KEY"
  temperature: 0.7

automation:
  enabled: true
  review_day: "Sunday"
  review_time: "09:00"
  notify_via: "github"
  github_issue: true

safety:
  medical_keywords: ["pain", "injury", "physiotherapy"]
  nutrition_keywords: ["diet", "macros", "supplement"]
  deload_on:
    - sleep_hours_below: 6
    - fatigue_score_above: 8
```

---

## Data Format: Workout CSV

**File:** `data/workout_log.csv`

**Columns:**
| Column | Type | Example |
|--------|------|---------|
| date | str (ISO 8601) | 2026-12-25 10:30 |
| exercise | str | Bench Press |
| sets | int | 5 |
| reps | int | 5 |
| weight_kg | float | 100.0 |
| rpe | int | 8 |
| notes | str | Good form |

**Example rows:**
```
date,exercise,sets,reps,weight_kg,rpe,notes
2026-12-25 10:30,Bench Press,5,5,100.0,8,Good form
2026-12-25 10:45,Incline DB,4,8,32.0,7,
2026-12-24 09:00,Squats,5,5,150.0,8,Strong
```

---

## Error Handling

**Common Errors & Solutions:**

| Error | Cause | Solution |
|-------|-------|----------|
| `FileNotFoundError: Config file not found` | Missing config.yaml | `cp config/config.example.yaml config/config.yaml` |
| `ValueError: OPENAI_API_KEY not set` | Missing API key | `export OPENAI_API_KEY=sk-...` |
| `No workouts found` | First run, no logs yet | Run `python main.py log` to add one |
| `ModuleNotFoundError` | Dependencies not installed | `pip install -r requirements.txt` |

---

## Extending the Agent

### Add a New Exercise Template
Edit `SPLIT_TEMPLATES` in `agent/planner.py`:

```python
SPLIT_TEMPLATES = {
    "PPL": {
        "Push": [..., "New Exercise"],
        ...
    }
}
```

### Custom Progression Rules
Modify `_plan_day()` in `agent/planner.py`:

```python
# Change progression threshold
if logger.should_progress(exercise, threshold_rpe=9):  # Stricter
    weight_increase = 5.0  # More aggressive
```

### Add Safety Keywords
Extend `check_safety()` in `agent/llm.py`:

```python
safety_keywords = {
    ...,
    "concussion": "Head injury flagged",
}
```

---

See [README.md](README.md) or [QUICKSTART.md](QUICKSTART.md) for more.
