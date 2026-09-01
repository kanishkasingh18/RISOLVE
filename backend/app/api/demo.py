from fastapi import APIRouter, Depends, Query
from app.events.demo_simulator import demo_simulator
from app.auth.dependencies import get_current_user, require_role
from app.models.user import User, UserRole

router = APIRouter(prefix="/demo", tags=["demo-simulation"])


@router.get("/status")
async def get_demo_status(current_user: User = Depends(get_current_user)):
    """
    GET /api/demo/status
    Get current execution status and telemetry for the development transaction simulator.
    """
    status_dict = demo_simulator.get_status_dict()
    status_dict["auth_mode"] = "DEMO"
    return status_dict


@router.post("/start")
async def start_demo(
    interval_seconds: float = Query(4.0, ge=1.0, le=30.0, description="Interval between synthetic transactions"),
    current_user: User = Depends(require_role(UserRole.RISK_ADMIN)),
):
    """
    POST /api/demo/start
    Start or resume the controlled development transaction simulator (Risk Admin only).
    """
    res = await demo_simulator.start(interval_seconds=interval_seconds)
    return {
        "message": "Demo simulation started",
        "details": res,
    }


@router.post("/pause")
async def pause_demo(current_user: User = Depends(require_role(UserRole.RISK_ADMIN))):
    """
    POST /api/demo/pause
    Pause the controlled development transaction simulator (Risk Admin only).
    """
    res = await demo_simulator.pause()
    return {
        "message": "Demo simulation paused",
        "details": res,
    }


@router.post("/stop")
async def stop_demo(current_user: User = Depends(require_role(UserRole.RISK_ADMIN))):
    """
    POST /api/demo/stop
    Stop the controlled development transaction simulator (Risk Admin only).
    """
    res = await demo_simulator.stop()
    return {
        "message": "Demo simulation stopped",
        "details": res,
    }
