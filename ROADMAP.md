# 🗺️ Development Roadmap

## v1.0 (Current) ✅
**Focus: Workout Planning**

**Completed:**
- ✅ Flexible logging (chat + CSV)
- ✅ LLM parsing (OpenAI)
- ✅ Weekly plan generation
- ✅ Auto-progression detection
- ✅ Safety checks (medical, extreme)
- ✅ GitHub Action automation
- ✅ Comprehensive test suite
- ✅ Full documentation

**Known Limitations:**
- No meal planning
- CSV only (no Sheets)
- No sleep/HR integration
- No form video feedback

---

## v1.1 (Near-term) 🎯
**Focus: Reliability & Usability**

### Nice-to-have features
- [ ] Google Sheets integration (optional, falls back to CSV)
- [ ] Email notifications (Sunday plan via email)
- [ ] Deload week suggestion based on fatigue
- [ ] Exercise substitution suggestions
- [ ] RPE feedback (did you match your effort?)

### Improvements
- [ ] Better LLM parsing error handling
- [ ] Workout format autodetection ("bench 100x5" vs "5×5 @ 100kg")
- [ ] Multiple athlete profiles (family/team)
- [ ] Export to PDF (weekly plan)
- [ ] CLI aliases (shorten commands)

### Testing
- [ ] Integration tests (end-to-end workflows)
- [ ] LLM parsing test cases (various formats)
- [ ] GitHub Action test run

---

## v2.0 (Mid-term) 📋
**Focus: Meal Planning & Nutrition**

### Core Features
- [ ] Meal planner
  - Recipe database (filterable by ingredients, time, diet type)
  - Nutrition lookup (macros, micros, calories)
  - Meal prep scheduling (cook once, eat 2-3 days)
  
- [ ] Grocery list generator
  - Aggregate from meal plan
  - Budget tracking (NZD)
  - Store-specific pricing
  - Fridge leftovers → meal suggestions
  
- [ ] Nutritionist escalation
  - Macro recommendations (1.6-2.2g protein/kg)
  - Calorie deficit guidance
  - Supplementation questions → professional

### Data
- [ ] Nutrition database (open-source or API)
- [ ] User recipe collection
- [ ] Ingredient preference tracking

### Integration
- [ ] Link meals to workout days
- [ ] Protein timing suggestions
- [ ] Macro tracking (optional)

---

## v2.1 (Mid-term)
**Focus: Health Integration**

### Devices
- [ ] Apple Watch integration
  - Sleep data
  - Heart rate trends
  - Activity rings

- [ ] Oura Ring support
  - Sleep quality score
  - Recovery recommendation

- [ ] Google Fit / Strava sync (optional)

### Smart Deload
- [ ] Automatic detection based on:
  - Sleep < 6 hours → Deload 15%
  - HRV (heart rate variability) low → Reduce intensity
  - Consecutive high effort days → Recovery day
  
- [ ] Fatigue scoring
  - Self-reported (1-10)
  - Device data (HR, HRV, sleep)
  - Combined recommendation

### Recovery Tracking
- [ ] Soreness log
- [ ] Mood tracking
- [ ] Energy levels

---

## v3.0 (Long-term) 🤖
**Focus: Advanced AI & Rearchitecture**

### Plan Rescuer
- [ ] Missed Tuesday?
  - Automatically reshuffle week
  - Adjust volume
  - Optimize recovery

- [ ] "I only have 30 minutes today"
  - Compress main lifts
  - Skip accessories
  - Suggest full-body alternative

### Form Feedback (Stretch Goal)
- [ ] Video upload
- [ ] AI form analysis (confidence score)
- [ ] Specific form cues
- [ ] Common error detection

### Coach Integration
- [ ] Share workout log with coach
- [ ] Coach comments on lifts
- [ ] Suggest form cues
- [ ] Request form check for video

### Social (Optional)
- [ ] Share progress (privacy controls)
- [ ] Leaderboard (Wilks score, etc.)
- [ ] Buddy system (workout together remotely)
- [ ] Public API for integrations

---

## Technical Debt & Improvements

### Code Quality
- [ ] Type hints (full coverage)
- [ ] Error messages (user-friendly)
- [ ] Logging (debug mode)
- [ ] Rate limiting (OpenAI API)

### Performance
- [ ] Cache LLM responses
- [ ] Batch API calls
- [ ] CSV indexing (for large datasets)
- [ ] Lazy loading of history

### Database (if needed)
- [ ] Consider SQLite for large histories
- [ ] Keep CSV export for transparency
- [ ] Migration guide (CSV → SQLite)

### Testing
- [ ] 100% code coverage target
- [ ] Integration test suite
- [ ] Performance benchmarks
- [ ] Load testing (GitHub Action)

### Documentation
- [ ] Video tutorials
- [ ] Example weekly plans
- [ ] Common scenarios & solutions
- [ ] Troubleshooting guide

---

## Branching Strategy

```
main (always stable)
├── feature/meal-planner
├── feature/google-sheets
├── feature/apple-watch
└── docs/video-tutorials
```

## Versioning

- **v1.x**: Workout planning (current focus)
- **v2.x**: Meal planning + health integration
- **v3.x**: Advanced AI, coaching, social

## Success Metrics (v1)

- ✅ 10+ workouts logged consistently
- ✅ Progression detected & applied correctly
- ✅ Safety checks catch edge cases
- ✅ GitHub Action runs weekly
- ✅ Test coverage > 80%

---

## Contribution Guidelines (Future)

If this becomes public:
1. Fork & create feature branch
2. Write tests first (TDD)
3. Ensure safety checks pass
4. Document changes
5. Submit PR with rationale

---

## Feedback Loop

**How to decide what to build next?**
1. Use v1 for 2-3 weeks
2. Log any pain points
3. Check what's most requested
4. Assess effort vs. benefit
5. Plan v1.1 or v2 accordingly

**v1 Pain Points (Track Here):**
- [ ] Hard to configure? 
- [ ] LLM parsing issues?
- [ ] Need more rep ranges?
- [ ] Want to track deload automatically?
- [ ] Need meal planning sooner?

---

## References

- OpenAI API: https://platform.openai.com/docs
- GitHub Actions: https://docs.github.com/en/actions
- Pydantic: https://docs.pydantic.dev/
- pytest: https://docs.pytest.org/

---

## Questions?

See [API_REFERENCE.md](API_REFERENCE.md) or [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md).

**Ready to extend?** Create a branch and start building! 🚀
