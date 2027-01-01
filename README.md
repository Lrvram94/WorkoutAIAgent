# Workout AI Agent

A local workout companion for logging exercises, reviewing progress, and
viewing a draft weekly plan.

**Current AI status:** The app does not use AI to log workouts or create
plans. The planner uses predefined workout templates and previously logged
weights; it does not learn from your data or automatically adjust intensity.
You can optionally use Claude separately to format a workout for manual import.
The app does not connect to Claude or send data to it.

## What works

- Log workouts in a local browser interface or enter structured JSON in the
  command line.
- View workout history by date, and edit or delete entries.
- See logged weights and reps over time for each exercise.
- Download a CSV backup and restore it with confirmation.
- View a draft weekly plan based on configured training days and split, with
  the last logged weight for matching exercises.

Workouts are stored in a local SQLite database, not a cloud database. Existing
CSV workouts are imported on first start; the original CSV is left untouched
and is not kept in sync. CSV backup and restore remain available. Restoring a
backup replaces the current workout history.

## Getting started

### Windows launcher

1. Install [Python 3.10 or newer](https://www.python.org/downloads/), enabling
   the Python launcher or adding Python to PATH during installation.
2. Download the repository and extract the ZIP completely, or clone it.
3. Double-click `start.bat` in the project folder. On first run it creates a
   virtual environment and installs dependencies; an internet connection is
   needed. It creates a configuration only if one does not already exist.
4. The app opens in your browser. Keep the launcher window open while using it;
   press Ctrl+C in that window to stop. If the browser does not open, visit
   [http://127.0.0.1:8000](http://127.0.0.1:8000).

Later launches reuse the environment and normally work offline. If port 8000
is already in use, stop the other application using it and try again. Your
workouts and configuration stay on this computer; keep backups.

### Manual setup

Alternatively, install Python dependencies and create your local configuration:

```powershell
python -m pip install -r requirements.txt
if (-not (Test-Path .\config\config.yaml)) { Copy-Item .\config\config.example.yaml .\config\config.yaml }
python web_app.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) on the same computer.
See [QUICKSTART.md](QUICKSTART.md) for configuration, backup, and optional
command-line instructions.

The interface is local and has no login. Other users of the computer may be
able to access it while it is running; it is not ready for public deployment.
Your configuration and default database are excluded from Git, so keep
separate backups. Avoid using the same database simultaneously on multiple
computers, including through a synced folder.

## Limitations

- The plan is an unvalidated draft. It does not check equipment, recovery,
  injuries, or exercise suitability, and does not recommend weight increases.
  Review exercises and loads with a qualified trainer. For pain or injury,
  stop the affected activity and seek advice from a qualified healthcare
  professional.
- Google Sheets sync, automatic progression, rescheduling, sleep-based
  adjustments, and scheduled weekly reviews are not ready for use.
- Some older documents describe planned or unfinished features rather than
  the current app.

## Testing

Run the focused web and planner tests:

```powershell
python -m pytest tests\test_sqlite_storage.py tests\test_web_app.py tests\test_planner.py tests\test_windows_launcher.py -q
```

## Lint and formatting checks

These development checks need Python and Node.js 22.18+ (22.x) or 24+. Node.js
is not needed to run the app.

```powershell
python -m pip install -r requirements-dev.txt
npm ci --ignore-scripts
python -m ruff check .
python -m ruff format --check .
npm run lint
npm run format:check
```

Ruff checks Python, ESLint checks JavaScript, and Prettier checks JavaScript,
HTML, and CSS formatting. Once pushed, GitHub Actions runs the same checks on
pushes and pull requests. A pre-existing bare exception in the unused legacy
LLM integration is excluded from Ruff's E722 check. To apply formatting
locally, run `python -m ruff format .` and `npm run format`.
