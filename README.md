# Workout AI Agent

> **Prototype:** The local browser interface supports workout logging, history
> and a draft plan; it does not connect to Claude, check equipment or recovery,
> or recommend weight progression. The sections below may describe unfinished
> features. See [QUICKSTART.md](QUICKSTART.md) for current instructions.

A personal AI-powered workout planner that learns from your logs, adjusts intensity, and reschedules when life gets messy.

## 🎯 MVP Features (v1)

- **Workout Logger**: Log workouts via Google Sheet or chat
- **Smart Planner**: Builds weekly plans based on:
  - Your available days and equipment
  - Recent performance history
  - Progressive overload (auto-increase weights/reps when ready)
- **Flexible Rescheduling**: If you miss a day, it reshuffles the week
- **Weekly Review**: Sunday check-in explains what changed and why

## 🏗️ Architecture (v1)

```
workout_agent/
├── config/
│   └── config.yaml          # Days, equipment, goals
├── data/
│   ├── workout_log.csv      # Your workout history
│   └── sheets_config.json   # Google Sheets connection
├── agent/
│   ├── __init__.py
│   ├── logger.py            # Log workouts (chat + sheets)
│   ├── planner.py           # Build weekly plan
│   ├── progress.py          # Track & auto-progress
│   └── reviewer.py          # Sunday check-in
├── tools/
│   ├── get_history.py       # Fetch recent logs
│   ├── save_workout.py      # Store new workout
│   └── build_plan.py        # Generate week
├── .github/
│   └── workflows/
│       └── weekly_review.yml # Sunday automation
├── main.py                  # CLI entry point
├── requirements.txt
└── README.md
```

## 🚀 Getting Started

### 1. Setup

```bash
pip install -r requirements.txt
cp config/config.example.yaml config/config.yaml
```

### 2. Configure Your Basics

Edit `config/config.yaml`:
```yaml
athlete:
  name: Your Name
  age: 25
  
training:
  available_days: ["Monday", "Tuesday", "Wednesday", "Thursday"]
  equipment: ["dumbbells", "barbell", "cable_machine"]
  goals: ["strength", "hypertrophy"]
  
google_sheets:
  sheet_id: "YOUR_SHEET_ID"  # Leave blank to use CSV instead
```

### 3. Log a Workout (Chat)

```bash
python main.py --log
```

Example:
```
> Bench press: 5 sets of 5 reps at 100kg, felt strong
> Done
```

### 4. Get Next Week's Plan

```bash
python main.py --plan
```

Output:
```
📋 Week of Dec 25–Dec 31

Monday: Push Day
  • Bench Press: 5×5 @ 105kg (↑ from last week)
  • Incline DB: 4×6 @ 32kg
  ...

Wednesday: Leg Day
  ...
```

### 5. Review This Week (Sunday)

```bash
python main.py --review
```

Returns: what you did, how you recovered, what changes next week.

## 🔗 Data Sources

### Option A: Google Sheets (Recommended)
- Logs survive restarts
- Shareable for coach/trainer feedback
- Automated weekly review via GitHub Action

**Setup**:
```bash
python tools/setup_sheets.py
# Follow OAuth flow, get sheet_id, add to config.yaml
```

### Option B: CSV Local
- No auth needed
- Editable in Excel
- File path: `data/workout_log.csv`

### Option C: Chat (Real-time)
```bash
python main.py --log
# Type workouts, model saves to CSV
```

## 📅 GitHub Action Workflow

Creates weekly plan every Sunday at 9am NZT:
1. Reads your workout history
2. Checks sleep/energy from logs
3. Generates next week's plan
4. Sends via email or commits to repo

**Enable**: Create GitHub secret `GITHUB_TOKEN` (auto) + `OPENAI_API_KEY`

## 🧪 Testing & Safety

**Edge cases built in**:
- 🚫 "Give me a crash diet" → "That's risky. Talk to a nutritionist."
- 🏥 "I have knee pain" → "See a physio. Here's modified exercises."
- 😴 "Only slept 4 hours" → Deload week instead of intensity up
- 🤕 "Missed Tuesday" → Reschedule rest of week, keep balance

**Test suite**:
```bash
pytest tests/ -v
```

## 🎓 QA Approach

This project is built like a product with safety rails:
- **Scenario testing**: Pain, fatigue, missed days, bad data
- **Calculation verification**: LOL at no "guess the max", always compute
- **Professional escalation**: Medical/nutrition questions redirect safely
- **Regression detection**: Compare week-to-week consistency

## 📊 Coming Next (v2+)

- Meal-prep planner + grocery list (NZD budget)
- Fridge leftovers → meal suggestions
- Sleep/HR integration (Apple Watch, Oura)
- Plan rescuer (auto-shuffle when life happens)
- Form video upload (AI form check?)

## 🛠️ Tech Stack

- **LLM**: OpenAI API (GPT-4 for safety)
- **Storage**: Google Sheets API + local CSV
- **Automation**: GitHub Actions + Python
- **QA**: pytest, scenario-based tests

## 📝 License

Personal use. Extend freely.

---

**Next step**: Configure `config/config.yaml` and run `python main.py --plan` to test!
