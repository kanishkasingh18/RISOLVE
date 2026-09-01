import asyncio
import logging
from typing import Dict, Any, Optional
from app.events.schemas import EventEnvelope, ActorType, EventSeverity
from app.events.bus import event_bus

logger = logging.getLogger("risolve.publisher")


async def publish_event(
    event_type: str,
    transaction_id: Optional[str] = None,
    case_id: Optional[int] = None,
    actor_type: str = ActorType.SYSTEM.value,
    severity: str = EventSeverity.INFO.value,
    payload: Optional[Dict[str, Any]] = None,
    correlation_id: Optional[str] = None,
) -> EventEnvelope:
    """
    Asynchronously create and publish an EventEnvelope to the event_bus.
    """
    envelope = EventEnvelope(
        event_type=event_type,
        transaction_id=transaction_id,
        case_id=case_id,
        actor_type=actor_type,
        severity=severity,
        payload=payload or {},
    )
    if correlation_id:
        envelope.correlation_id = correlation_id

    await event_bus.publish(envelope)
    return envelope


def publish_event_sync(
    event_type: str,
    transaction_id: Optional[str] = None,
    case_id: Optional[int] = None,
    actor_type: str = ActorType.SYSTEM.value,
    severity: str = EventSeverity.INFO.value,
    payload: Optional[Dict[str, Any]] = None,
    correlation_id: Optional[str] = None,
) -> Optional[EventEnvelope]:
    """
    Synchronous wrapper to publish events from sync SQLAlchemy service calls.
    Schedules publication onto running asyncio loop or creates task.
    """
    envelope = EventEnvelope(
        event_type=event_type,
        transaction_id=transaction_id,
        case_id=case_id,
        actor_type=actor_type,
        severity=severity,
        payload=payload or {},
    )
    if correlation_id:
        envelope.correlation_id = correlation_id

    try:
        loop = asyncio.get_running_loop()
        if loop.is_running():
            loop.create_task(event_bus.publish(envelope))
            return envelope
    except RuntimeError:
        # No running asyncio event loop in current thread
        pass

    # Fallback to asyncio.run if outside an active event loop
    try:
        asyncio.run(event_bus.publish(envelope))
    except Exception as exc:
        logger.warning(f"[PublisherSync] Failed to publish event: {exc}")

    return envelope
