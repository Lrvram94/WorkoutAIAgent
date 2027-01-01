import http.client
import json
import threading
import csv
import io
import sqlite3
import sys

import pytest

from agent.config import load_config
from agent.logger import Workout
from agent.planner import WorkoutPlanner
from web_app import WorkoutServer
import web_app


@pytest.fixture
def server(tmp_path):
    config = load_config("config/config.example.yaml")
    config.data.csv_path = str(tmp_path / "workouts.csv")
    app = WorkoutServer(("127.0.0.1", 0), config)
    thread = threading.Thread(target=app.serve_forever, daemon=True)
    thread.start()
    yield app
    app.shutdown()
    thread.join()
    app.server_close()


def request(server, method, path, body=None, headers=None):
    connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
    try:
        connection.request(method, path, body=body, headers=headers or {})
        response = connection.getresponse()
        return response.status, response.read()
    finally:
        connection.close()


def state(server):
    status, body = request(server, "GET", "/api/state")
    assert status == 200
    return json.loads(body)


def post(server, path, data):
    headers = {
        "Content-Type": "application/json",
        "X-Workout-Token": server.token,
        "Origin": f"http://127.0.0.1:{server.server_port}",
    }
    return request(server, "POST", path, json.dumps(data), headers)


def test_log_workout_and_show_it_in_history_and_plan(server):
    status, page = request(server, "GET", "/")
    assert status == 200
    assert b"Log a workout" in page
    status, body = request(server, "GET", "/api/state")
    assert status == 200
    token = json.loads(body)["token"]
    workout = {
        "date": "2026-12-25",
        "exercise": "Bench Press",
        "sets": 3,
        "reps": 8,
        "weight_kg": 25,
        "rpe": 7,
        "notes": "steady",
    }
    headers = {
        "Content-Type": "application/json",
        "X-Workout-Token": token,
        "Origin": f"http://127.0.0.1:{server.server_port}",
    }
    status, _ = request(server, "POST", "/api/workouts", json.dumps(workout), headers)
    assert status == 201
    status, body = request(server, "GET", "/api/state")
    data = json.loads(body)
    assert status == 200
    assert data["history"][0]["exercise"] == "Bench Press"
    assert data["plan"][0]["exercises"][0]["weight_kg"] == 25


def test_invalid_or_unauthorized_requests_do_not_save(server):
    workout = {
        "date": "2026-12-25",
        "exercise": "Squats",
        "sets": 0,
        "reps": 8,
        "weight_kg": 25,
        "rpe": 7,
        "notes": "",
    }
    origin = f"http://127.0.0.1:{server.server_port}"
    headers = {
        "Content-Type": "application/json",
        "X-Workout-Token": server.token,
        "Origin": "http://example.com",
    }
    assert request(server, "POST", "/api/workouts", json.dumps(workout), headers)[0] == 403
    headers["Origin"] = origin
    status, body = request(server, "POST", "/api/workouts", json.dumps(workout), headers)
    assert status == 400
    assert "sets" in json.loads(body)["error"]
    assert server.logger.get_history() == []
    assert request(server, "GET", "/api/state", headers={"Host": "example.com"})[0] == 400


def test_exercise_picker_includes_templates_and_custom_history(server):
    workout = {
        "date": "2026-12-25",
        "exercise": "My Custom Exercise",
        "sets": 3,
        "reps": 8,
        "weight_kg": 25,
        "rpe": 7,
        "notes": "",
    }
    assert post(server, "/api/workouts", workout)[0] == 201
    choices = state(server)["exercises"]
    assert "Bench Press" in choices
    assert "My Custom Exercise" in choices
    assert {
        "Dumbbell Curls",
        "Hammer Curls",
        "Cable Curls",
        "Preacher Curls",
        "Concentration Curls",
        "Incline Dumbbell Curls",
    } <= set(choices)
    groups = state(server)["exercise_groups"]
    assert [group["name"] for group in groups] == [
        "Legs",
        "Chest",
        "Back",
        "Shoulders",
        "Biceps",
        "Triceps",
        "Other exercises",
    ]
    assert "Squats" in groups[0]["exercises"]
    assert "Bench Press" in groups[1]["exercises"]
    assert {
        "Dumbbell Bench Press",
        "Incline Barbell Press",
        "Incline Dumbbell Press",
        "Decline Barbell Press",
        "Decline Dumbbell Press",
        "Dumbbell Chest Fly",
        "Cable Chest Fly",
    } <= set(groups[1]["exercises"])
    assert {"Rack Pulls", "Seated Cable Row"} <= set(groups[2]["exercises"])
    assert "Hammer Curls" in groups[4]["exercises"]
    assert "My Custom Exercise" in groups[-1]["exercises"]
    assert set(choices) == {name for group in groups for name in group["exercises"]}
    assert len({name.casefold() for name in choices}) == len(choices)
    planned = {
        exercise
        for split in WorkoutPlanner.SPLIT_TEMPLATES.values()
        for exercises in split.values()
        for exercise in exercises
    }
    assert planned <= set(choices)


def test_past_workouts_include_all_entries_grouped_by_date(server):
    assert state(server)["past_workouts"] == []
    for i in range(35):
        day = "2026-12-24" if i < 32 else "2026-12-25"
        timestamp = f"{day} 08:30" if i == 31 else day
        server.logger.log_workout(Workout(timestamp, f"Exercise {i}", 3, 8, i, rpe=7))
    result = state(server)
    assert len(result["history"]) == 30
    groups = result["past_workouts"]
    assert [group["date"] for group in groups] == ["2026-12-25", "2026-12-24"]
    assert len(groups[0]["workouts"]) == 3
    assert len(groups[1]["workouts"]) == 32
    assert any(workout["exercise"] == "Exercise 0" for workout in groups[1]["workouts"])
    assert any(workout["exercise"] == "Exercise 31" for workout in groups[1]["workouts"])


def test_edit_and_delete_target_correct_duplicate_and_refresh_plan(server):
    workout = {
        "date": "2026-12-25",
        "exercise": "Bench Press",
        "sets": 3,
        "reps": 8,
        "weight_kg": 25,
        "rpe": 7,
        "notes": "",
    }
    assert post(server, "/api/workouts", workout)[0] == 201
    assert post(server, "/api/workouts", workout)[0] == 201
    original = state(server)
    newer, older = original["history"]
    updated = {**workout, "weight_kg": 30}
    status, _ = post(
        server,
        "/api/workouts/update",
        {
            "index": newer["index"],
            "revision": original["revision"],
            "workout": updated,
        },
    )
    assert status == 200
    after_edit = state(server)
    assert [entry["weight_kg"] for entry in after_edit["history"]] == [30, 25]
    assert after_edit["plan"][0]["exercises"][0]["weight_kg"] == 30
    status, _ = post(
        server,
        "/api/workouts/delete",
        {
            "index": older["index"],
            "revision": after_edit["revision"],
        },
    )
    assert status == 200
    assert [entry["weight_kg"] for entry in state(server)["history"]] == [30]


def test_stale_edit_and_invalid_edit_leave_history_unchanged(server):
    workout = {
        "date": "2026-12-25",
        "exercise": "Bench Press",
        "sets": 3,
        "reps": 8,
        "weight_kg": 25,
        "rpe": 7,
        "notes": "",
    }
    assert post(server, "/api/workouts", workout)[0] == 201
    old_state = state(server)
    assert post(server, "/api/workouts", {**workout, "exercise": "Squats"})[0] == 201
    status, _ = post(
        server,
        "/api/workouts/delete",
        {
            "index": old_state["history"][0]["index"],
            "revision": old_state["revision"],
        },
    )
    assert status == 409
    current = state(server)
    status, _ = post(
        server,
        "/api/workouts/update",
        {
            "index": current["history"][0]["index"],
            "revision": current["revision"],
            "workout": {**workout, "sets": 0},
        },
    )
    assert status == 400
    assert len(state(server)["history"]) == 2


def test_edits_preserve_extra_columns_and_existing_entries(server):
    content = (
        "date,exercise,sets,reps,weight_kg,rpe,notes,extra\r\n"
        "2026-12-25,Bench Press,3,8,25,7,,keep me\r\n"
    )
    assert (
        post(
            server,
            "/api/backup/restore",
            {
                "revision": state(server)["revision"],
                "csv": content,
            },
        )[0]
        == 200
    )
    snapshot = state(server)
    workout = {
        "date": "2026-12-25",
        "exercise": "Bench Press",
        "sets": 3,
        "reps": 8,
        "weight_kg": 30,
        "rpe": 7,
        "notes": "",
    }
    assert (
        post(
            server,
            "/api/workouts/update",
            {
                "index": snapshot["history"][0]["index"],
                "revision": snapshot["revision"],
                "workout": workout,
            },
        )[0]
        == 200
    )
    assert post(server, "/api/workouts", workout)[0] == 201
    rows = list(csv.DictReader(io.StringIO(server.logger.backup().decode("utf-8"))))
    assert rows[0]["extra"] == "keep me"
    assert rows[1]["extra"] == ""


def test_failed_delete_does_not_destroy_original(server):
    workout = {
        "date": "2026-12-25",
        "exercise": "Bench Press",
        "sets": 3,
        "reps": 8,
        "weight_kg": 25,
        "rpe": 7,
        "notes": "",
    }
    assert post(server, "/api/workouts", workout)[0] == 201
    snapshot = state(server)
    before = server.logger.backup()
    with sqlite3.connect(server.logger.db_path) as db:
        db.execute(
            "CREATE TRIGGER reject_delete BEFORE DELETE ON workouts "
            "BEGIN SELECT RAISE(ABORT, 'delete failed'); END"
        )
    status, _ = post(
        server,
        "/api/workouts/delete",
        {
            "index": snapshot["history"][0]["index"],
            "revision": snapshot["revision"],
        },
    )
    assert status == 500
    assert server.logger.backup() == before


def test_external_change_before_edit_is_not_overwritten(server):
    workout = {
        "date": "2026-12-25",
        "exercise": "Bench Press",
        "sets": 3,
        "reps": 8,
        "weight_kg": 25,
        "rpe": 7,
        "notes": "",
    }
    assert post(server, "/api/workouts", workout)[0] == 201
    snapshot = state(server)
    with sqlite3.connect(server.logger.db_path) as db:
        row = db.execute("SELECT id, data FROM workouts").fetchone()
        data = json.loads(row[1])
        data["notes"] = "external"
        db.execute("UPDATE workouts SET data = ? WHERE id = ?", (json.dumps(data), row[0]))
    status, _ = post(
        server,
        "/api/workouts/delete",
        {
            "index": snapshot["history"][0]["index"],
            "revision": snapshot["revision"],
        },
    )
    assert status == 409
    assert state(server)["history"][0]["notes"] == "external"


def test_backup_restore_round_trip_preserves_legacy_dates_and_extra_columns(server):
    original = (
        b"date,exercise,sets,reps,weight_kg,rpe,notes,extra\r\n"
        b"2026-12-24 08:30,Bench Press,3,8,25,0,steady,keep\r\n"
    )
    assert (
        post(
            server,
            "/api/backup/restore",
            {
                "revision": state(server)["revision"],
                "csv": original.decode("utf-8"),
            },
        )[0]
        == 200
    )
    status, backup = request(server, "GET", "/api/backup")
    assert status == 200 and backup == original
    assert (
        post(
            server,
            "/api/workouts",
            {
                "date": "2026-12-25",
                "exercise": "Squats",
                "sets": 3,
                "reps": 8,
                "weight_kg": 30,
                "rpe": 7,
                "notes": "",
            },
        )[0]
        == 201
    )
    revision = state(server)["revision"]
    status, _ = post(
        server,
        "/api/backup/restore",
        {
            "revision": revision,
            "csv": backup.decode("utf-8"),
        },
    )
    assert status == 200
    assert server.logger.backup() == original
    assert state(server)["past_workouts"][0]["workouts"][0]["exercise"] == "Bench Press"


@pytest.mark.parametrize(
    "backup",
    [
        "date,exercise\n2026-12-25,Bench Press\n",
        "date,exercise,sets,reps,weight_kg,rpe,notes\n2026-12-25,Squats,0,8,30,7,\n",
        "date,exercise,sets,reps,weight_kg,rpe,notes\n2026-12-25,Squats,3,8,nan,7,\n",
        "date,exercise,sets,reps,weight_kg,rpe,notes\nnot-a-date,Squats,3,8,30,7,\n",
        'date,exercise,sets,reps,weight_kg,rpe,notes\n2026-12-25,"unclosed\n',
    ],
)
def test_invalid_backup_does_not_replace_history(server, backup):
    original = server.logger.backup()
    status, _ = post(
        server,
        "/api/backup/restore",
        {
            "revision": state(server)["revision"],
            "csv": backup,
        },
    )
    assert status == 400
    assert server.logger.backup() == original


def test_restore_rejects_stale_revision_and_unauthorized_requests(server):
    initial = state(server)
    backup = server.logger.backup().decode("utf-8")
    assert (
        post(
            server,
            "/api/workouts",
            {
                "date": "2026-12-25",
                "exercise": "Squats",
                "sets": 3,
                "reps": 8,
                "weight_kg": 30,
                "rpe": 7,
                "notes": "",
            },
        )[0]
        == 201
    )
    current = server.logger.backup()
    payload = {"revision": initial["revision"], "csv": backup}
    assert post(server, "/api/backup/restore", payload)[0] == 409
    assert (
        request(
            server,
            "POST",
            "/api/backup/restore",
            json.dumps(payload),
            {"Content-Type": "application/json"},
        )[0]
        == 403
    )
    assert server.logger.backup() == current


def test_restore_failed_insert_rolls_back_current_history(server, monkeypatch):
    assert (
        post(
            server,
            "/api/workouts",
            {
                "date": "2026-12-25",
                "exercise": "Squats",
                "sets": 3,
                "reps": 8,
                "weight_kg": 30,
                "rpe": 7,
                "notes": "",
            },
        )[0]
        == 201
    )
    revision = state(server)["revision"]
    original = server.logger.backup()

    def fail_insert(*args):
        raise sqlite3.OperationalError("insert failed")

    monkeypatch.setattr(server.logger, "_insert", fail_insert)
    status, _ = post(
        server,
        "/api/backup/restore",
        {
            "revision": revision,
            "csv": original.decode("utf-8"),
        },
    )
    assert status == 500
    assert server.logger.backup() == original


def test_external_change_before_restore_is_not_overwritten(server):
    assert (
        post(
            server,
            "/api/workouts",
            {
                "date": "2026-12-25",
                "exercise": "Squats",
                "sets": 3,
                "reps": 8,
                "weight_kg": 30,
                "rpe": 7,
                "notes": "",
            },
        )[0]
        == 201
    )
    revision = state(server)["revision"]
    original = server.logger.backup()
    with sqlite3.connect(server.logger.db_path) as db:
        row = db.execute("SELECT id, data FROM workouts").fetchone()
        data = json.loads(row[1])
        data["notes"] = "external"
        db.execute("UPDATE workouts SET data = ? WHERE id = ?", (json.dumps(data), row[0]))
    status, _ = post(
        server,
        "/api/backup/restore",
        {
            "revision": revision,
            "csv": original.decode("utf-8"),
        },
    )
    assert status == 409
    assert state(server)["history"][0]["notes"] == "external"


def test_edit_older_entry_outside_recent_history(server):
    for i in range(31):
        server.logger.log_workout(Workout("2026-12-24", f"Exercise {i}", 3, 8, i, rpe=7))
    snapshot = state(server)
    old = next(
        entry
        for entry in snapshot["past_workouts"][0]["workouts"]
        if entry["exercise"] == "Exercise 0"
    )
    assert old not in snapshot["history"]
    status, _ = post(
        server,
        "/api/workouts/update",
        {
            "index": old["index"],
            "revision": snapshot["revision"],
            "workout": {
                "date": "2026-12-24",
                "exercise": "Exercise 0",
                "sets": 3,
                "reps": 10,
                "weight_kg": 2,
                "rpe": 7,
                "notes": "",
            },
        },
    )
    assert status == 200
    updated = next(
        entry
        for entry in state(server)["past_workouts"][0]["workouts"]
        if entry["exercise"] == "Exercise 0"
    )
    assert (updated["weight_kg"], updated["reps"]) == (2, 10)


def test_busy_port_does_not_start_csv_migration(server, tmp_path):
    config = load_config("config/config.example.yaml")
    source = tmp_path / "legacy.csv"
    source.write_text("invalid\n", encoding="utf-8")
    config.data.csv_path = str(source)
    with pytest.raises(OSError):
        WorkoutServer(("127.0.0.1", server.server_port), config)
    assert not (tmp_path / "legacy.sqlite3").exists()
    assert source.read_text(encoding="utf-8") == "invalid\n"


def test_server_can_restart_after_a_request(tmp_path):
    config = load_config("config/config.example.yaml")
    config.data.csv_path = str(tmp_path / "workouts.csv")
    first = WorkoutServer(("127.0.0.1", 0), config)
    thread = threading.Thread(target=first.serve_forever)
    thread.start()
    port = first.server_port
    try:
        assert request(first, "GET", "/api/state")[0] == 200
    finally:
        first.shutdown()
        thread.join()
        first.server_close()
    second = WorkoutServer(("127.0.0.1", port), config)
    second.server_close()


def test_storage_initialization_failure_releases_port(tmp_path, monkeypatch):
    config = load_config("config/config.example.yaml")
    config.data.csv_path = str(tmp_path / "workouts.csv")
    port = None
    original_bind = WorkoutServer.server_bind

    def capture_port(server):
        nonlocal port
        original_bind(server)
        port = server.server_port

    def fail_storage(_config):
        raise ValueError("Invalid storage")

    with monkeypatch.context() as patch:
        patch.setattr(WorkoutServer, "server_bind", capture_port)
        patch.setattr(web_app, "create_logger", fail_storage)
        with pytest.raises(ValueError, match="Invalid storage"):
            WorkoutServer(("127.0.0.1", 0), config)

    assert port is not None
    server = WorkoutServer(("127.0.0.1", port), config)
    server.server_close()


@pytest.mark.parametrize("result", [True, False])
def test_optional_browser_opens_after_server_initialization(monkeypatch, capsys, result):
    events = []

    class FakeServer:
        server_port = 43210

        def __init__(self, address, config):
            events.append("initialized")

        def serve_forever(self):
            events.append("serving")

        def server_close(self):
            events.append("closed")

    def open_browser(url):
        assert url == "http://127.0.0.1:43210"
        events.append("browser")
        return result

    monkeypatch.setattr(web_app, "WorkoutServer", FakeServer)
    monkeypatch.setattr(web_app, "load_config", lambda: None)
    monkeypatch.setattr(web_app.webbrowser, "open", open_browser)
    monkeypatch.setattr(sys, "argv", ["web_app.py", "--open-browser"])
    web_app.main()
    assert events == ["initialized", "browser", "serving", "closed"]
    if not result:
        assert "Open http://127.0.0.1:43210 manually" in capsys.readouterr().out
