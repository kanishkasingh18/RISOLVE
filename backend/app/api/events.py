import asyncio
import json
import logging
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.events.bus import event_bus
from app.events.schemas import EventEnvelope, EventType, EventSeverity
from app.auth.security import decode_access_token
from app.auth.service import get_user_by_username
from app.database.session import get_db
from app.models.user import User

logger = logging.getLogger("risolve.api.events")

router = APIRouter(tags=["realtime-events"])
_sse_bearer = HTTPBearer(auto_error=False)


async def get_sse_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_sse_bearer),
    token_query: str | None = Query(None, alias="token"),
    db: Session = Depends(get_db),
) -> User:
    """Authenticate SSE clients via Bearer header or ?token= (required by browser EventSource)."""
    token = credentials.credentials if (credentials and credentials.credentials) else token_query
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "UNAUTHORIZED", "message": "Authentication required. Token missing."},
            headers={"WWW-Authenticate": "Bearer"},
        )
    payload = decode_access_token(token)
    if not payload or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "UNAUTHORIZED", "message": "Invalid or expired access token."},
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = get_user_by_username(db, payload["sub"])
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "UNAUTHORIZED", "message": "User not found or inactive."},
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


@router.get("/stream")
async def stream_events(
    transaction_id: Optional[str] = Query(
        None, description="Optional transaction_id to filter events for a specific case"
    ),
    severity: Optional[str] = Query(
        None, description="Optional severity filter (INFO, WARNING, HIGH, CRITICAL)"
    ),
    current_user: User = Depends(get_sse_user),
):
    """
    GET /api/events/stream
    Authenticated Server-Sent Events (SSE) stream delivering real-time risk operations telemetry to connected clients.
    """

    async def event_generator():
        logger.info(f"[SSE Stream] Client connected: {current_user.username}. Filter transaction_id={transaction_id}")

        # 1. Send initial connection greeting / handshake event
        initial_envelope = EventEnvelope(
            event_type=EventType.SYSTEM_HEALTH_CHANGED.value,
            actor_type="SYSTEM",
            severity=EventSeverity.INFO.value,
            payload={
                "stream_status": "CONNECTED",
                "connected_at": datetime.now(timezone.utc).isoformat(),
                "filter_transaction_id": transaction_id,
                "user": current_user.username,
            },
        )
        yield f"id: {initial_envelope.event_id}\nevent: {initial_envelope.event_type}\ndata: {initial_envelope.model_dump_json()}\n\n"

        # 2. Consume events from event_bus
        subscriber = event_bus.subscribe(transaction_id_filter=transaction_id)
        
        try:
            while True:
                try:
                    # Wait for next event with 15s timeout for heartbeat ping
                    event: EventEnvelope = await asyncio.wait_for(
                        subscriber.__anext__(), timeout=15.0
                    )

                    # Severity filter check
                    if severity and event.severity.upper() != severity.upper():
                        continue

                    data_json = event.model_dump_json()
                    yield f"id: {event.event_id}\nevent: {event.event_type}\ndata: {data_json}\n\n"

                except asyncio.TimeoutError:
                    # Heartbeat comment to keep connection alive through proxies
                    yield ": ping\n\n"

        except (asyncio.CancelledError, StopAsyncIteration):
            logger.info("[SSE Stream] Client connection closed.")
        except Exception as exc:
            logger.warning(f"[SSE Stream] Stream error: {exc}")

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
