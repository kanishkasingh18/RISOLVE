from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session
from sqlalchemy import text, inspect
from datetime import datetime, timezone

from app.database.session import get_db, engine
from app.services.risk_scoring import risk_scoring_service
from app.ai.provider import get_ai_provider
from app.events.bus import event_bus
from app.core.config import settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health_liveness_check():
    """
    GET /api/health
    Liveness probe answering: Is the FastAPI process alive?
    """
    return {
        "status": "healthy",
        "service": "risolve-api",
        "version": settings.VERSION,
        "environment": settings.RISOLVE_ENV,
        "auth_mode": settings.RISOLVE_AUTH_MODE,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/ready")
@router.get("/readiness")
def operational_readiness_check(response: Response, db: Session = Depends(get_db)):
    """
    GET /api/ready
    Readiness probe verifying critical sub-systems:
    - Database connection & schema tables
    - ML Engine artifact load
    - AI Provider state
    - Realtime Event Bus
    """
    components = {}
    overall_status = "ready"

    # 1. Database Check
    db_type = engine.dialect.name.upper() if engine.dialect.name != "sqlite" else "SQLite"
    try:
        db.execute(text("SELECT 1"))
        components["database"] = {"status": "connected", "type": db_type}
    except Exception as e:
        overall_status = "unhealthy"
        components["database"] = {"status": "failed", "type": db_type, "error": str(e)}

    # 2. Database Tables Check
    try:
        tables = ["transactions", "merchants", "customers", "risk_cases", "case_audit_events", "users"]
        existing_tables = set(inspect(engine).get_table_names())
        missing = [t for t in tables if t not in existing_tables]
        if missing:
            overall_status = "degraded"
            components["tables"] = {"status": "missing", "missing_tables": missing}
        else:
            components["tables"] = {"status": "all_present", "count": len(tables)}
    except Exception as e:
        components["tables"] = {"status": "failed", "error": str(e)}

    # 3. ML Model Artifact Check
    try:
        model_loaded = hasattr(risk_scoring_service, "model") and risk_scoring_service.model is not None
        if model_loaded:
            components["ml_model"] = {
                "status": "loaded",
                "model_type": "RandomForestClassifier",
                "threshold": 0.4,
            }
            components["ml_engine"] = {
                "status": "ready",
                "model_type": "RandomForestClassifier",
                "threshold": 0.4,
            }
        else:
            overall_status = "unhealthy"
            components["ml_model"] = {"status": "not_loaded"}
            components["ml_engine"] = {"status": "unhealthy"}
    except Exception as e:
        overall_status = "unhealthy"
        components["ml_model"] = {"status": "failed", "error": str(e)}

    # 4. AI Provider Check
    try:
        provider = get_ai_provider()
        provider_name = provider.__class__.__name__.replace("Provider", "")
        components["ai_provider"] = {
            "status": "available",
            "provider_type": provider_name,
            "configured_mode": settings.AI_PROVIDER,
        }
    except Exception as e:
        if overall_status == "ready":
            overall_status = "degraded"
        components["ai_provider"] = {"status": "failed", "error": str(e)}

    # 5. Realtime Bus Check
    try:
        bus_active = hasattr(event_bus, "subscribers")
        components["realtime_bus"] = {
            "status": "ready" if bus_active else "degraded",
            "subscriber_count": len(event_bus.subscribers) if bus_active else 0,
        }
    except Exception as e:
        components["realtime_bus"] = {"status": "degraded", "error": str(e)}

    # Set HTTP status code based on readiness
    if overall_status == "unhealthy":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return {
        "status": overall_status,
        "environment": settings.RISOLVE_ENV,
        "auth_mode": settings.RISOLVE_AUTH_MODE,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "components": components,
    }
