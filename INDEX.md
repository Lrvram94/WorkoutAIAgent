# 🏋️ Workout AI Agent - Project Index

A personal AI-powered workout planner that learns from your logs, automatically progresses weights, and reschedules when life gets messy. **Built with QA rigor: scenario testing, safety-first design, computed progressions (no guessing).**

## 📚 Documentation Guide

**Start here:**
- **[QUICKSTART.md](QUICKSTART.md)** ⚡ - 5-minute setup (copy config, set API key, log first workout)
- **[README.md](README.md)** 📖 - Full feature overview & motivation

**Understand the system:**
- **[PROJECT_SUMMARY.md](PROJECT_SUMMARY.md)** 🎯 - Comprehensive summary (what's built, why, how it works)
- **[ARCHITECTURE.md](ARCHITECTURE.md)** 🏗️ - Decision trees, data flow diagrams, safety escalation

**Use it:**
- **[API_REFERENCE.md](API_REFERENCE.md)** 🔧 - Tool signatures, classes, CLI commands
- **[main.py](main.py)** 💻 - CLI entry point with all commands

## 🚀 Quick Start (Copy-Paste)

```bash
# 1. Install
pip install -r requirements.txt

# 2. Configure
cp config/config.example.yaml config/config.yaml
# Edit config/config.yaml with your name, days, equipment

# 3. Set API key
export OPENAI_API_KEY=sk-...

# 4. Log a workout
python main.py log
# Type: "Bench press: 5 sets of 5 reps at 100kg, RPE 8, strong"
# Type: "Done"

# 5. Get next week's plan
python main.py plan

# 6. Run tests (optional)
pytest tests/ -v
```

## 🎯 Core Features (v1)

### Flexible Logging
✅ **Chat interface** - `python main.py log` for natural language entry  
✅ **Local CSV storage** - `data/workout_log.csv` (editable, transparent)  
✅ **LLM parsing** - OpenAI converts "bench 5×5 @ 100kg" into structured data  

### Smart Planning
✅ **Weekly plans** - Built around your available days & equipment  
✅ **Auto-progression** - +2.5kg (strength) or +1.25kg (hypertrophy) when ready  
✅ **Progression detection** - Last 2-3 sessions RPE ≥ 8 triggers increase  
✅ **Multiple splits** - PPL, Upper/Lower, Full Body  

### Safety-First
✅ **Medical escalation** - Pain/injury → "Talk to physio"  
✅ **Nutrition disclaimer** - Diet questions → "Talk to dietitian"  
✅ **Deload detection** - Low sleep → Reduce intensity  
✅ **Input validation** - No negative weights, RPE out of range, etc.  

### Automation
✅ **GitHub Action** - Runs every Sunday 9am NZT  
✅ **Weekly issue** - Creates GitHub issue with your plan  

## 📁 Project Structure

```
workout AI Agent/
├── agent/                    # Core modules
│   ├── config.py            # YAML loader + Pydantic schemas
│   ├── logger.py            # Workout logging & CSV persistence
│   ├── planner.py           # Weekly plan generation & progression
│   └── llm.py               # OpenAI integration + safety checks
├── tools/                   # Reusable tools
│   └── core.py              # get_history, save_workout, build_plan
├── config/
│   ├── config.example.yaml  # Template (copy this!)
│   └── sample.yaml          # Pre-filled example
├── data/                    # (empty, will store workout_log.csv)
├── tests/
│   ├── test_planner.py      # Planner, progression, edge cases
│   └── test_safety.py       # Safety escalation, validation
├── .github/workflows/
│   └── weekly_review.yml    # Sunday automation
├── main.py                  # CLI entry point
├── requirements.txt         # Dependencies
├── README.md                # Feature overview
├── QUICKSTART.md            # 5-minute setup
├── PROJECT_SUMMARY.md       # Comprehensive summary
├── ARCHITECTURE.md          # Decision trees & data flow
├── API_REFERENCE.md         # Tool signatures & classes
└── .gitignore
```

## 💻 Commands

| Command | Purpose |
|---------|---------|
| `python main.py log` | Log a workout interactively |
| `python main.py plan` | Generate next week's plan |
| `python main.py history [--exercise NAME] [--limit N]` | View recent workouts |
| `python main.py progress EXERCISE` | Check if ready to progress |
| `pytest tests/ -v` | Run test suite |

## 🧪 Testing

Comprehensive test suite with scenario-based validation:

```bash
# All tests
pytest tests/ -v

# Planner tests (progression, edge cases)
pytest tests/test_planner.py -v

# Safety tests (medical keywords, validation)
pytest tests/test_safety.py -v
```

## 📊 Data Format

Workouts stored in `data/workout_log.csv`:

```
date,exercise,sets,reps,weight_kg,rpe,notes
2026-12-25 10:30,Bench Press,5,5,100.0,8,Good form
2026-12-25 10:45,Incline DB,4,8,32.0,7,
```

Editable in Excel, Google Sheets, or any text editor.

## 🔒 Safety Features

**Medical Keywords**
- "pain", "injury", "physiotherapy", "doctor" → Escalate to professional

**Extreme Inputs**
- Crash diet, steroids, etc. → Flag and explain risks

**Smart Deload**
- Sleep < 6 hours → Reduce weight by 15%
- Consecutive missed days → Reshuffle week

**Input Validation**
- No negative weights/reps
- RPE must be 1-10
- Exercise name required

## 🎓 Key Design Principles

✅ **QA Mindset** - Scenario-based testing, edge case handling, safety-first  
✅ **Computed Progressions** - No guessing, always calculate  
✅ **Professional Escalation** - Medical/nutrition redirects to experts  
✅ **Transparent Data** - CSV is human-readable, editable  
✅ **No Premature Complexity** - Python + OpenAI is enough for v1  

## 🚧 Coming Next (v2+)

- Meal planning & grocery lists (NZD budget)
- Sleep/HR integration (Apple Watch, Oura)
- Plan rescuer (auto-shuffle when life happens)
- Form video upload & AI form check
- Coach feedback system

## 📚 Documentation Index

| File | Purpose | Read Time |
|------|---------|-----------|
| [QUICKSTART.md](QUICKSTART.md) | 5-minute setup | 5 min |
| [README.md](README.md) | Feature overview | 10 min |
| [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) | Complete summary | 15 min |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Decision trees & flows | 10 min |
| [API_REFERENCE.md](API_REFERENCE.md) | Tool signatures & classes | 15 min |

## ✨ What You Get

- ✅ Full Python codebase (20+ files)
- ✅ Comprehensive documentation (5 guides)
- ✅ Test suite with scenario validation
- ✅ GitHub Action automation
- ✅ CLI tools for all workflows
- ✅ Safety-first LLM integration
- ✅ CSV persistence (no database needed)

## 🤔 Why This Design?

**CSV instead of database?**
- Transparent, editable, shareable
- Zero infrastructure
- Scales fine for personal use

**Python + OpenAI?**
- Simple, powerful, enough for v1
- Avoids premature complexity
- Easy to extend

**Computed progression?**
- Consistency is measurable
- LLM doesn't hallucinate strength
- User can override anytime

**GitHub Actions?**
- Free automation
- Keeps data in repo
- Simple workflow

## 📞 Support

**Can't find something?**
1. Check [API_REFERENCE.md](API_REFERENCE.md) for tool signatures
2. Check [QUICKSTART.md](QUICKSTART.md) for setup issues
3. Run `pytest tests/ -v` to verify everything works
4. Check [ARCHITECTURE.md](ARCHITECTURE.md) for how it works

**Troubleshooting:**
- "Config not found" → `cp config/config.example.yaml config/config.yaml`
- "OPENAI_API_KEY not set" → `export OPENAI_API_KEY=sk-...`
- "No workouts found" → Run `python main.py log` to add one

## 🎓 Portfolio Value

This project demonstrates:
- ✅ QA mindset (scenario testing, safety-first)
- ✅ LLM integration (safe API usage, escalation)
- ✅ Data persistence (CSV handling, history)
- ✅ CLI tooling (argparse, structured commands)
- ✅ Configuration management (YAML, Pydantic)
- ✅ GitHub Actions automation
- ✅ Python best practices (type hints, testing)

## 🚀 Next Steps

1. **Read** [QUICKSTART.md](QUICKSTART.md) (5 min)
2. **Configure** `config/config.yaml` with your details
3. **Set API key** `export OPENAI_API_KEY=sk-...`
4. **Log first workout** `python main.py log`
5. **Get plan** `python main.py plan`
6. **Run tests** `pytest tests/ -v`

---

**Ready?** Start with [QUICKSTART.md](QUICKSTART.md) →

**Questions?** See [API_REFERENCE.md](API_REFERENCE.md) or [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) →
