# Quick Start Guide

## 1. Start on Windows

Install [Python 3.10 or newer](https://www.python.org/downloads/) and enable the
Python launcher or add Python to PATH during installation. Download the
repository and extract the ZIP completely, or clone it. Double-click `start.bat`
in the project folder.

On the first run, the launcher creates `.venv` and installs dependencies;
internet access is needed. It creates `config\config.yaml` from the example
only if you do not already have one. Later launches reuse the environment and
normally work offline. Keep the launcher window open, and press Ctrl+C to stop.
If the browser does not open automatically, visit
[http://127.0.0.1:8000](http://127.0.0.1:8000).

If Python is not found, install it with the options above and try again. If
dependency installation fails, check your internet connection and retry. If
port 8000 is in use, stop the other application using it before retrying. If
the launcher reports an incomplete `.venv`, rename that folder before retrying.

### Manual setup

Alternatively, install dependencies from the project directory:

```powershell
python -m pip install -r requirements.txt
```

Then create your configuration:

```powershell
if (-not (Test-Path .\config\config.yaml)) { Copy-Item .\config\config.example.yaml .\config\config.yaml }
```

Edit `config\config.yaml` and check your available training days and split.
Do not copy over an existing personal config unless you intend to replace it.

## 2. Configuration and storage

Workouts are stored in SQLite. By default, the database is
`data\workout_log.sqlite3`; if you configured a different `csv_path`, the
database uses that path with a `.sqlite3` extension. You may instead set
`data.sqlite_path` to an explicit database path. Existing configurations with
`source: csv` are treated as legacy settings and use SQLite too.

Before upgrading, stop any older running instances of the app. On the first
start, an existing CSV at `csv_path` is imported into the new database. The
CSV is left unchanged as a historical copy; later changes are saved only in
SQLite and do not update that CSV. If the import fails, the app reports the
error and does not change the CSV; fix the CSV before retrying. Do not delete
or move the CSV until you have verified your history and saved a fresh backup.
If the database is removed, the next start treats it as a new database and
imports the CSV again if it still exists.

## 3. Open the workout interface

The Windows launcher opens the app automatically. If starting manually, run
`python web_app.py`, then open
[http://127.0.0.1:8000](http://127.0.0.1:8000) on this computer.
Enter an exercise and select **Save exercise**. Your recent activity and draft
plan appear on the same page. Choose an exercise by body part, or select
**Other** to add a custom exercise.
Use **Edit** or **Delete** next to an entry in **Recent activity** or **Past
workouts** to correct it; deleting asks for confirmation. If the history
changed elsewhere, refresh before retrying. Open a date under **Past workouts**
to see all exercises logged that day.
Choose an exercise under **Exercise progress** to see its logged weight and
reps in chronological order. Points are evenly spaced and each represents one
entry, including multiple entries on the same date; the table shows exact values.

Use **Download backup** to export your current database as a CSV in a safe
location. To
restore, select a backup under **Backup & restore** and confirm. Restoring
**replaces all current workouts**, rather than merging them, so download a
fresh backup first. Invalid backups and outdated changes are rejected without
replacing the current file. The restore request is limited to 32 MiB,
including request formatting.
The database and exported backups are local files. Avoid accessing the same
SQLite database simultaneously from multiple computers or through a synced
folder; export a CSV backup to transfer workouts instead. Default database files
are ignored by Git; ensure a custom database path is also excluded.
Press Ctrl+C in the terminal to stop the server.
The interface is local and has no login; other users of this computer may be
able to access it while it is running.

## 4. Optional: use Claude to format a workout

Claude is optional: you can write the JSON yourself. The program does not
connect to Claude or send any data to it. If you choose to use Claude, decide
what personal information you are comfortable sharing with that service.

Ask Claude:

> Convert my workout into one single-line JSON object per exercise with exactly
> these fields: `date` (YYYY-MM-DD), `exercise`, `sets`, `reps`, `weight_kg`,
> `rpe` (1-10), and `notes`. Do not guess missing values; ask me for them.
> Output JSON only.

Check the result yourself. For example:

```json
{"date":"2026-12-25","exercise":"Bench Press","sets":3,"reps":8,"weight_kg":25,"rpe":7,"notes":"steady"}
```

Run `python main.py log`, paste one object on a single line, and confirm with
`y` to save. Type `done` to finish. You can paste several entries, confirming
each one. A zero weight can be used for bodyweight exercises.

## 5. Optional: use the command line

```powershell
python main.py history
python main.py history --exercise "Bench Press"
python main.py plan
```

The plan is an **unvalidated draft**, not personalized exercise advice: it
does not check equipment, recovery, injuries or exercise suitability. It shows
the last logged weight without recommending an increase, or indicates that no
weight has been logged. Review exercises and loads with a qualified trainer.
For pain or injury, stop the affected activity and seek advice from a qualified
healthcare professional.

### "OPENAI_API_KEY not set"

The manual logging workflow does not require an OpenAI or Claude API key.
Do not paste API keys into the chat or commit them to Git.

## Limitations

Google Sheets sync, automatic progression, sleep-based deloads, rescheduling,
and the scheduled GitHub review are not ready for use. The scheduled workflow
does not have access to your ignored local config or workout database. The other
older project documents may describe features that have not been implemented.

## Testing

```powershell
python -m pytest tests\test_sqlite_storage.py tests\test_web_app.py tests\test_planner.py tests\test_windows_launcher.py -q
```
