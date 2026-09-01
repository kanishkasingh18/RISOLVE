import pytest
import os
import sys
from fastapi.testclient import TestClient

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from app.main import app

client = TestClient(app)


def test_demo_simulator_lifecycle():
    """Verify demo simulator start, status, pause, and stop endpoints."""
    # 1. Get status initially
    res1 = client.get("/api/demo/status")
    assert res1.status_code == 200
    data1 = res1.json()
    assert "status" in data1
    assert "events_generated" in data1

    # 2. Start demo
    res_start = client.post("/api/demo/start?interval_seconds=1.0")
    assert res_start.status_code == 200
    data_start = res_start.json()
    assert data_start["details"]["status"] == "RUNNING"

    # 3. Check status while running
    res_running = client.get("/api/demo/status")
    assert res_running.status_code == 200
    assert res_running.json()["status"] == "RUNNING"

    # 4. Pause demo
    res_pause = client.post("/api/demo/pause")
    assert res_pause.status_code == 200
    assert res_pause.json()["details"]["status"] == "PAUSED"

    # 5. Stop demo
    res_stop = client.post("/api/demo/stop")
    assert res_stop.status_code == 200
    assert res_stop.json()["details"]["status"] == "STOPPED"
