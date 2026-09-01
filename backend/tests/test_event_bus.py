import pytest
import asyncio
from app.events.schemas import EventEnvelope, EventType, ActorType, EventSeverity
from app.events.bus import EventBus
from app.events.publisher import publish_event


@pytest.mark.anyio
async def test_event_envelope_validation():
    envelope = EventEnvelope(
        event_type=EventType.CASE_STATUS_CHANGED.value,
        transaction_id="DEMO-RS-004",
        case_id=4,
        actor_type=ActorType.SYSTEM.value,
        severity=EventSeverity.INFO.value,
        payload={"previous_status": "INVESTIGATING", "new_status": "REVIEW_READY"},
    )

    assert envelope.event_id is not None
    assert envelope.event_type == "CASE_STATUS_CHANGED"
    assert envelope.transaction_id == "DEMO-RS-004"
    assert envelope.payload["new_status"] == "REVIEW_READY"


@pytest.mark.anyio
async def test_event_bus_publish_subscribe():
    bus = EventBus()

    received = []

    async def consumer():
        async for evt in bus.subscribe():
            received.append(evt)
            if len(received) >= 2:
                break

    consumer_task = asyncio.create_task(consumer())
    await asyncio.sleep(0.05)

    evt1 = EventEnvelope(event_type=EventType.TRANSACTION_RECEIVED.value, transaction_id="TX-101")
    evt2 = EventEnvelope(event_type=EventType.RISK_SCORE_GENERATED.value, transaction_id="TX-101")

    await bus.publish(evt1)
    await bus.publish(evt2)

    await asyncio.wait_for(consumer_task, timeout=2.0)

    assert len(received) == 2
    assert received[0].transaction_id == "TX-101"
    assert received[1].event_type == "RISK_SCORE_GENERATED"


@pytest.mark.anyio
async def test_event_bus_filtered_subscription():
    bus = EventBus()

    received = []

    async def consumer():
        async for evt in bus.subscribe(transaction_id_filter="DEMO-RS-004"):
            received.append(evt)
            if len(received) >= 1:
                break

    consumer_task = asyncio.create_task(consumer())
    await asyncio.sleep(0.05)

    evt_other = EventEnvelope(event_type=EventType.TRANSACTION_RECEIVED.value, transaction_id="DEMO-RS-001")
    evt_target = EventEnvelope(event_type=EventType.TRANSACTION_RECEIVED.value, transaction_id="DEMO-RS-004")

    await bus.publish(evt_other)
    await bus.publish(evt_target)

    await asyncio.wait_for(consumer_task, timeout=2.0)

    assert len(received) == 1
    assert received[0].transaction_id == "DEMO-RS-004"


@pytest.mark.anyio
async def test_subscriber_cleanup_on_cancel():
    bus = EventBus()
    assert bus.subscriber_count == 0

    async def short_consumer():
        async for _ in bus.subscribe():
            pass

    task = asyncio.create_task(short_consumer())
    await asyncio.sleep(0.05)

    assert bus.subscriber_count == 1

    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass

    assert bus.subscriber_count == 0
