import sys
import os
import pytest

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.main import app
from app.auth.dependencies import get_current_user
from app.models.user import User, UserRole

@pytest.fixture(autouse=True)
def default_auth_override(request):
    """
    Automatically override get_current_user dependency for existing Phase 1-13 tests
    to simulate an authenticated admin session, while allowing test_security.py,
    test_sse_events.py, and test_e2e_journey.py to test raw un-overridden authentication enforcement.
    """
    test_path = str(request.node.fspath)
    if "test_security.py" in test_path or "test_sse_events.py" in test_path or "test_e2e_journey.py" in test_path:
        app.dependency_overrides.pop(get_current_user, None)
    else:
        app.dependency_overrides[get_current_user] = lambda: User(
            id=1,
            username="analyst",
            display_name="Kanishka Demo",
            role=UserRole.RISK_ADMIN,
            is_active=True
        )
    yield
    app.dependency_overrides.pop(get_current_user, None)
