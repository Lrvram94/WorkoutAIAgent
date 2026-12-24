# Quick Start Guide

## 1. Install Dependencies

```bash
pip install -r requirements.txt
```

## 2. Set Up Your Config

Copy and customize the example config:

```bash
cp config/config.example.yaml config/config.yaml
```

Edit `config/config.yaml` with your details:
- **Your name, age, gender**
- **Training days you're available** (e.g., Mon/Wed/Fri)
- **Equipment access** (dumbbells, barbell, cables, etc.)
- **Training split** (PPL, UL, Full Body, etc.)
- **Goals** (strength, hypertrophy, or both)
- **Estimated 1RMs** (for calculating working weights)

## 3. Set OpenAI API Key

```bash
export OPENAI_API_KEY=sk-...
```

Or add to `.env` (create `.env` file):
```
OPENAI_API_KEY=sk-...
```

## 4. Log Your First Workout

```bash
python main.py log
```

Example input:
```
Bench press: 5 sets of 5 reps at 100kg, RPE 8, felt strong
Incline dumbbells: 4 sets of 8 reps at 32kg
Done
```

## 5. Get Next Week's Plan

```bash
python main.py plan
```

Output:
```
📋 Week of 2026-12-29 – 2027-01-04

Monday: Push Day
  • Bench Press: 5×5 @ 105kg ↑ Progressed
  • Incline Dumbbell Press: 4×8 @ 32kg
  ...
```

## 6. Check Progression Status

```bash
python main.py progress "Bench Press"
```

Output shows recent history and whether you're ready to increase weight.

## 7. View Recent Workouts

```bash
# Show all recent workouts
python main.py history

# Show specific exercise
python main.py history --exercise "Bench Press" --limit 5
```

## Commands Reference

| Command | Description |
|---------|-------------|
| `python main.py log` | Interactively log a workout |
| `python main.py plan` | Generate next week's plan |
| `python main.py history [--exercise NAME] [--limit N]` | Show recent workouts |
| `python main.py progress EXERCISE` | Check if ready to progress |

## Safety Features

The agent automatically checks for:
- ✅ **Pain or injury** → Escalates to physiotherapist
- ✅ **Extreme diet requests** → Refers to dietitian
- ✅ **Low sleep** → Recommends deload week
- ✅ **Missed days** → Reshuffles the week

If you mention pain, injury, or medical concerns, it will respond:
> "That sounds serious. Please consult a physiotherapist or doctor before continuing. In the meantime, here are some modified exercises..."

## GitHub Action Setup (Optional)

To get automatic weekly plans every Sunday at 9am NZT:

1. **Add secret to GitHub**:
   - Go to Settings → Secrets → New repository secret
   - Name: `OPENAI_API_KEY`
   - Value: Your OpenAI API key

2. **Enable Actions**:
   - GitHub automatically enables Actions
   - Workflow runs Sunday 8pm UTC (9am NZT)
   - Creates an issue with your weekly plan

## Testing

Run the test suite:

```bash
pytest tests/ -v
```

Test specific module:
```bash
pytest tests/test_planner.py -v
pytest tests/test_safety.py -v
```

## Progression Rules

The planner automatically increases weight when:
- **Last 2-3 workouts** had RPE ≥ 8 (felt challenging)
- **Training frequency** shows consistent workouts

Increase by:
- **Strength (5×5 rep range)**: +2.5kg
- **Hypertrophy (4×8 rep range)**: +1.25kg

## Data Storage

Workouts are saved to `data/workout_log.csv`:

| date | exercise | sets | reps | weight_kg | rpe | notes |
|------|----------|------|------|-----------|-----|-------|
| 2026-12-25 10:30 | Bench Press | 5 | 5 | 100.0 | 8 | Good form |
| 2026-12-25 10:45 | Incline DB | 4 | 8 | 32.0 | 7 | |

You can open and edit this in Excel, Google Sheets, or any text editor.

## Troubleshooting

**"Config file not found"**
```bash
cp config/config.example.yaml config/config.yaml
# Then edit config/config.yaml
```

**"OPENAI_API_KEY not set"**
```bash
export OPENAI_API_KEY=sk-...
```

**"No workouts found"**
- You haven't logged any workouts yet
- Run `python main.py log` to add one

**Tests failing**
- Ensure OPENAI_API_KEY is set
- Run `pip install -r requirements.txt` again
- Check Python version (3.9+)

## Next Steps

After running a few weeks:
1. Review the CSV to spot patterns
2. Adjust estimated 1RMs as you get stronger
3. Consider moving training days based on how you feel
4. Try different rep ranges (5×5 for strength, 4×8 for hypertrophy)

---

Need help? Check [README.md](README.md) for feature overview or create an issue.
