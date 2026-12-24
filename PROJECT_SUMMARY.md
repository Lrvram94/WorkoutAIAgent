# Project Summary: Workout AI Agent v1

## 📋 What's Built

A foundational **workout planning AI agent** that learns from your logs and builds progressive training plans. This is the first version focused on **workout planning with smart progression**.

## 🎯 Core Features (v1)

### 1. **Flexible Data Logging**
- **Chat interface** (`python main.py log`): Natural language workout entry
- **Local CSV storage** (`data/workout_log.csv`): Editable, persistent
- **Automatic parsing**: LLM converts "bench press 5x5 @ 100kg" into structured data

### 2. **Intelligent Weekly Planner**
- Builds plans around your available days and equipment
- **Auto-progression**: Increases weight by 2.5kg (strength) or 1.25kg (hypertrophy) when ready
- **Progression detection**: Tracks recent RPE (Rate of Perceived Exertion)
- Supports PPL, Upper/Lower, Full Body splits

### 3. **LLM Integration**
- OpenAI API for natural language processing
- **Safety checks** built-in:
  - 🏥 Pain/injury → Escalates to physiotherapist
  - 🍽️ Diet questions → Refers to dietitian  
  - 💊 Extreme measures → Flags and explains risks
- Conversational feedback and encouragement

### 4. **GitHub Action Automation** (Optional)
- Runs every Sunday 9am NZT
- Generates next week's plan automatically
- Creates GitHub issue with your plan

### 5. **Built-In Safety Rails**
- Medical keyword detection
- Deload recommendations for low sleep
- Validation of weights, reps, RPE ranges
- Professional escalation for concerning inputs

## 📁 Project Structure

```
workout AI Agent/
├── agent/
│   ├── config.py          # Configuration loader (YAML)
│   ├── logger.py          # Workout logging & persistence
│   ├── planner.py         # Weekly plan generation
│   └── llm.py             # OpenAI integration & safety
├── tools/
│   └── core.py            # Reusable tools (get_history, save_workout, build_plan)
├── config/
│   ├── config.example.yaml # Template to copy
│   └── sample.yaml        # Pre-filled example
├── data/
│   └── workout_log.csv    # Your workout history
├── tests/
│   ├── test_planner.py    # Planner & progression tests
│   └── test_safety.py     # Safety escalation tests
├── .github/workflows/
│   └── weekly_review.yml  # Sunday automation
├── main.py                # CLI entry point
├── requirements.txt       # Dependencies
├── README.md              # Feature overview
├── QUICKSTART.md          # Getting started
└── .gitignore
```

## 🚀 Getting Started (5 min)

### Step 1: Install
```bash
pip install -r requirements.txt
```

### Step 2: Configure
```bash
cp config/config.example.yaml config/config.yaml
# Edit with your name, days, equipment, goals
```

### Step 3: Set API Key
```bash
export OPENAI_API_KEY=sk-...
```

### Step 4: Log a Workout
```bash
python main.py log
# Type: "Bench press: 5 sets of 5 reps at 100kg, RPE 8"
# Type: "Done"
```

### Step 5: Get Next Week's Plan
```bash
python main.py plan
```

## 🛠️ Commands

| Command | Purpose |
|---------|---------|
| `python main.py log` | Interactively log workouts |
| `python main.py plan` | Generate next week's plan |
| `python main.py history [--exercise NAME]` | View recent workouts |
| `python main.py progress EXERCISE` | Check if ready to progress |
| `pytest tests/ -v` | Run test suite |

## 📊 How Progression Works

**Detection:**
- Tracks last 2-3 workouts for each exercise
- Checks if RPE (Perceived Exertion) ≥ 8
- Requires 2+ sessions showing high RPE

**Automatic Weight Increase:**
- **Strength (5×5)**: +2.5kg
- **Hypertrophy (4×8)**: +1.25kg

**You Control:**
- When to actually increase (plan suggests, you execute)
- Rep ranges per split
- 1RM estimates for calculating working weights

## 🔒 Safety-First Design

The agent is built to **fail safely**:

✅ **Pain mentioned?** → "Talk to a physio, here are modified exercises"
✅ **Injury reported?** → "See a doctor before continuing"
✅ **Crash diet?** → "That's risky. Talk to a dietitian"
✅ **Only slept 4 hours?** → Deload recommendation
✅ **Missed Tuesday?** → Automatically reshuffles the week

**No guessing at nutrition, medical advice, or extreme measures.**

## 📈 Testing & Validation

### Scenario Testing (Built-in)
- Empty history (no workouts yet)
- Missed days (reshuffling)
- Inconsistent logging format
- Extreme inputs (negative weights, invalid RPE)
- Safety triggers (pain, injury, diet)

### Run Tests
```bash
pytest tests/ -v                    # All tests
pytest tests/test_planner.py -v    # Planner only
pytest tests/test_safety.py -v     # Safety checks
```

## 💾 Data Format

**CSV Columns:**
```
date,exercise,sets,reps,weight_kg,rpe,notes
2026-12-25 10:30,Bench Press,5,5,100.0,8,Good form
2026-12-25 10:45,Incline DB,4,8,32.0,7,
```

Editable in Excel, Google Sheets, or any text editor. No database—just a CSV.

## 🎓 QA Mindset

This project is built with **QA principles**:

1. **Scenario-based**: Tests edge cases (pain, low sleep, missed days)
2. **Calculation verification**: No "guess the max"—always compute
3. **Professional escalation**: Medical/nutrition redirects to professionals
4. **Regression detection**: Week-to-week consistency checks
5. **User safety**: Fail-safe defaults for uncertain inputs

## 🔄 Data Flow

```
User Input (Chat/CSV)
    ↓
LLM Parsing (OpenAI API)
    ↓
Safety Check (Medical keywords? Extreme inputs?)
    ↓
Persist (CSV append)
    ↓
Planning Phase:
  - Read history
  - Detect progression readiness
  - Apply auto-increases
  - Format weekly plan
    ↓
Output (Console / GitHub Issue)
```

## 📦 Dependencies

- **openai**: LLM API calls
- **pydantic**: Configuration validation
- **pyyaml**: Config files
- **google-auth**: (Optional) Google Sheets
- **pytest**: Testing

## 🚧 What's NOT Included Yet (v2+)

- ❌ Meal planning
- ❌ Grocery lists
- ❌ Sleep/HR integration
- ❌ Form video analysis
- ❌ Coach feedback system
- ❌ Google Sheets sync

## 🎓 Portfolio Value

This project demonstrates:
- ✅ **QA mindset**: Test-driven, scenario-based, safety-first
- ✅ **LLM integration**: Safe API usage with escalation
- ✅ **Data persistence**: CSV handling, history tracking
- ✅ **CLI tooling**: argparse, structured commands
- ✅ **Configuration management**: YAML, Pydantic validation
- ✅ **GitHub Actions**: Automation workflows
- ✅ **Python best practices**: Type hints, modular design, testing

## 🤔 Key Decisions

**Why no crash frameworks?**
- Python + OpenAI is enough for v1
- Avoids premature complexity

**Why CSV instead of DB?**
- Transparent, editable, shareable
- Zero infrastructure
- Scales fine for personal use

**Why progression is computed, not guessed?**
- Consistency is measurable
- LLM doesn't hallucinate strength
- User can override anytime

**Why GitHub Actions?**
- Free automation
- Keeps data in repo
- Simple workflow

## 📝 Next Steps

1. **Copy config template**: `cp config/config.example.yaml config/config.yaml`
2. **Fill in your details** (name, days, equipment, 1RMs)
3. **Set API key**: `export OPENAI_API_KEY=sk-...`
4. **Log first workout**: `python main.py log`
5. **Get plan**: `python main.py plan`
6. **Run tests**: `pytest tests/ -v`

## 🎯 Success Criteria

✅ Agent builds plans based on your logs  
✅ Auto-progression works (RPE-triggered)  
✅ Safety checks catch medical questions  
✅ CSV persists across sessions  
✅ Tests validate edge cases  
✅ GitHub Action runs on schedule  

---

**Ready to get started?** See [QUICKSTART.md](QUICKSTART.md)

**Want the full picture?** See [README.md](README.md)
