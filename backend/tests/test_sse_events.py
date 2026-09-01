import pytest
import os
import sys
from fastapi.testclient import TestClient

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from app.main import app
from app.events.bus import event_bus
from app.events.schemas import EventEnvelope, EventType
from app.auth.security import create_access_token

client = TestClient(app)


def test_sse_stream_initial_handshake():
    """Verify GET /api/events/stream establishes text/event-stream response and sends initial event with valid token."""
    token = create_access_token({"sub": "analyst", "role": "RISK_ANALYST"})
    with client.stream("GET", f"/api/events/stream?token={token}") as response:
        assert response.status_code == 200
        assert "text/event-stream" in response.headers["content-type"]

        lines = []
        for line in response.iter_lines():
            if line:
                lines.append(line)
            if len(lines) >= 3:
                break

        content = "\n".join(lines)
        assert "SYSTEM_HEALTH_CHANGED" in content
        assert "stream_status" in content
