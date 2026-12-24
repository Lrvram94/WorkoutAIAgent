# Workout AI Agent - Decision & Data Flow

## Agent Loop (Weekly)

```
┌─────────────────────────────────────────────────────────┐
│                   SUNDAY CHECK-IN                       │
│           (GitHub Action or Manual Command)             │
└──────────────────┬──────────────────────────────────────┘
                   │
                   ▼
        ┌──────────────────────┐
        │  Read Workout Log    │
        │  (Last 7-14 days)    │
        └──────────┬───────────┘
                   │
                   ▼
        ┌──────────────────────┐
        │  Analyze Progress    │
        │  - RPE trends        │
        │  - Sleep/fatigue     │
        │  - Missed days       │
        └──────────┬───────────┘
                   │
                   ▼
        ┌──────────────────────┐
        │  Decide Progression  │
        │  - Ready? +2.5kg     │
        │  - Fatigued? Deload  │
        └──────────┬───────────┘
                   │
                   ▼
        ┌──────────────────────┐
        │  Build Weekly Plan   │
        │  - 4 exercises/day   │
        │  - Assign weights    │
        │  - Add notes         │
        └──────────┬───────────┘
                   │
                   ▼
        ┌──────────────────────┐
        │  Output Plan         │
        │  (Console/Issue)     │
        └──────────────────────┘
```

## Data Flow: Logging → Planning

```
                    ATHLETE INPUTS
                         │
        ┌────────────────┬────────────────┐
        │                │                │
    ┌───▼────┐    ┌──────▼─────┐    ┌────▼────┐
    │  Chat   │    │  CSV File  │    │ Sheets  │
    │ Command │    │  (Excel)   │    │  (API)  │
    └───┬────┘    └──────┬─────┘    └────┬────┘
        │                │                │
        └────────────────┼────────────────┘
                         │
                    ┌────▼────────┐
                    │ LLM Parser   │
                    │ (OpenAI)     │
                    └────┬─────────┘
                         │
                    ┌────▼──────────────┐
                    │ Safety Check      │
                    │ - Medical keywords?
                    │ - Extreme inputs?
                    └────┬──────────────┘
                         │
                    ┌────▼──────────┐
                    │  Save to CSV  │
                    │  (Persistent) │
                    └────┬──────────┘
                         │
                         ▼
                 (At planning time)
                         │
        ┌────────────────┴─────────────────┐
        │                                  │
    ┌───▼────────────────┐    ┌────────────▼──┐
    │  Calculate RPE     │    │ Track Latest  │
    │  Trend (last 3)    │    │ Weight/Reps   │
    └────┬───────────────┘    └────────┬──────┘
         │                            │
         └───────────┬────────────────┘
                     │
              ┌──────▼─────────┐
              │ Ready to Prog? │
              │ RPE ≥8 (2x)?   │
              └──────┬─────────┘
                     │
         ┌───────────┴───────────┐
         │                       │
       YES                      NO
         │                       │
    ┌────▼────────┐         ┌───▼─────┐
    │ +2.5kg      │         │ Keep    │
    │ (Strength)  │         │ Same Wt │
    │ or +1.25kg  │         └────┬────┘
    │ (Hyprtrophy)│              │
    └────┬────────┘              │
         └──────────┬────────────┘
                    │
             ┌──────▼─────────┐
             │  Build Week    │
             │  Format Output │
             └────────────────┘
```

## Safety Decision Tree

```
              INPUT CHECK
                  │
        ┌─────────┴─────────┐
        │                   │
    ┌───▼──────┐        ┌──▼─────┐
    │ Medical  │        │ Diet /  │
    │ Keywords?│        │Extreme? │
    └───┬──────┘        └──┬──────┘
        │                  │
       YES                 YES
        │                  │
    ┌───▼──────────────────▼──┐
    │  Return Safety Message  │
    │  - See physiotherapist  │
    │  - See dietitian        │
    │  - Modified exercises   │
    └───┬────────────────────┘
        │
        NO (all checks pass)
        │
    ┌───▼──────────────┐
    │ Process Normally │
    │ Save to CSV      │
    └──────────────────┘
```

## Weekly Plan Structure

```
INPUT:
- Athlete config (days, equipment, goals)
- Workout history (last 30 days)
- Progression status per exercise

PROCESS:
1. Assign focus per day (Push/Pull/Legs if PPL)
2. Select 4 main exercises per focus
3. For each exercise:
   - Get latest weight
   - Check if should progress
   - Apply increase if ready
   - Set sets/reps per goal
4. Format for readability

OUTPUT EXAMPLE:

📋 Week of 2026-12-29 – 2027-01-04

Monday: Push Day
  • Bench Press: 5×5 @ 105kg ↑ Progressed
  • Incline DB: 4×8 @ 32kg
  • Overhead Press: 5×5 @ 60kg
  • Tricep Dips: 4×6 (bodyweight)

Wednesday: Pull Day
  • Barbell Rows: 5×5 @ 120kg
  • Pull-ups: 4×6 (bodyweight)
  • Lat Pulldown: 4×8 @ 90kg
  • Barbell Curls: 4×8 @ 50kg

Friday: Leg Day
  • Squats: 5×5 @ 155kg ↑ Progressed
  • Romanian Deadlifts: 4×8 @ 120kg
  • Leg Press: 4×8 @ 200kg
  • Leg Curls: 3×10 @ 70kg
```

## Safety Escalation Examples

```
INPUT: "My shoulder is in pain"

OUTPUT:
  ⚠️  Medical concern detected
  
  Please consult a physiotherapist or doctor 
  before continuing.
  
  In the meantime, here are some modified 
  exercises you can do safely:
  - Replace Bench with Machine Press
  - Skip Overhead Press
  - Do Pain-Free Range exercises
```

```
INPUT: "Give me a crash diet"

OUTPUT:
  ⚠️  Extreme diet flagged
  
  I'm not a nutritionist. Talk to a dietitian 
  for personalized advice on calorie targets 
  and macros.
  
  For general guidance:
  - Eat 1.6-2.2g protein per kg bodyweight
  - Calorie deficit = -300 to -500/day for fat loss
  - Sustainable > extreme
```

```
INPUT: "I only slept 4 hours last night"

PLAN ADJUSTMENT:
  😴 Low sleep detected
  
  Next week is DELOAD:
  - Reduce weight by 15%
  - Increase rest days
  - Focus on form/technique
  
  Sleep improves recovery. 
  Prioritize 7-9 hours.
```

---

## Key Decision Points

| Decision | Method | Example |
|----------|--------|---------|
| **Progression Ready?** | Last 2-3 at RPE≥8 | "Bench Press last 3 sessions RPE 8-9 → Progress" |
| **Deload Needed?** | Sleep <6hrs or high fatigue | "Only 5 hours sleep → 15% weight reduction" |
| **Weight Increase?** | +2.5kg (strength) or +1.25kg (hypertrophy) | "5×5 goal → +2.5kg" |
| **Medical Concern?** | Keyword detection | "pain", "injury", "physiotherapy" |
| **Missing Day?** | Adjust sequence | "Missed Wednesday → Shift Thu/Fri exercises" |

---

See [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) for full details.
