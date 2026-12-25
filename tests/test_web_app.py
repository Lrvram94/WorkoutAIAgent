import http.client
import json
import threading

import pytest

from agent.config import load_config
from web_app import WorkoutServer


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


def test_log_workout_and_show_it_in_history_and_plan(server):
    status, page = request(server, "GET", "/")
    assert status == 200
    assert b"Log a workout" in page
    status, body = request(server, "GET", "/api/state")
    assert status == 200
    token = json.loads(body)["token"]
    workout = {"date": "2026-12-25", "exercise": "Bench Press", "sets": 3,
               "reps": 8, "weight_kg": 25, "rpe": 7, "notes": "steady"}
    headers = {"Content-Type": "application/json", "X-Workout-Token": token,
               "Origin": f"http://127.0.0.1:{server.server_port}"}
    status, _ = request(server, "POST", "/api/workouts", json.dumps(workout), headers)
    assert status == 201
    status, body = request(server, "GET", "/api/state")
    data = json.loads(body)
    assert status == 200
    assert data["history"][0]["exercise"] == "Bench Press"
    assert data["plan"][0]["exercises"][0]["weight_kg"] == 25


def test_invalid_or_unauthorized_requests_do_not_save(server):
    workout = {"date": "2026-12-25", "exercise": "Squats", "sets": 0,
               "reps": 8, "weight_kg": 25, "rpe": 7, "notes": ""}
    origin = f"http://127.0.0.1:{server.server_port}"
    headers = {"Content-Type": "application/json", "X-Workout-Token": server.token,
               "Origin": "http://example.com"}
    assert request(server, "POST", "/api/workouts", json.dumps(workout), headers)[0] == 403
    headers["Origin"] = origin
    status, body = request(server, "POST", "/api/workouts", json.dumps(workout), headers)
    assert status == 400
    assert "sets" in json.loads(body)["error"]
    assert server.logger.get_history() == []
    assert request(server, "GET", "/api/state", headers={"Host": "example.com"})[0] == 400
