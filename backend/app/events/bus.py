import asyncio
import logging
from typing import Set, AsyncGenerator, Optional
from app.events.schemas import EventEnvelope

logger = logging.getLogger("risolve.events")
logger.setLevel(logging.INFO)


class EventBus:
    """
    In-process asynchronous event bus for RISOLVE.
    Exposes publish/subscribe capabilities for real-time SSE streaming.
    Isolated behind abstraction so it can be swapped for Redis/Kafka in production.
    """

    def __init__(self):
        self._subscribers: Set[asyncio.Queue] = set()
        self._lock = asyncio.Lock()
        self._total_published: int = 0

    @property
    def subscriber_count(self) -> int:
        return len(self._subscribers)

    @property
    def total_published(self) -> int:
        return self._total_published

    async def publish(self, event: EventEnvelope) -> None:
        """
        Broadcast an event envelope to all connected subscribers.
        Non-blocking for publishers; handles slow/stalled subscribers gracefully.
        """
        self._total_published += 1
        logger.debug(f"[EventBus] Publishing event: {event.event_type} ({event.event_id})")

        async with self._lock:
            subscribers = list(self._subscribers)

        for queue in subscribers:
            try:
                if queue.full():
                    # Evict oldest event if queue is full to prevent memory leak
                    try:
                        queue.get_nowait()
                    except asyncio.QueueEmpty:
                        pass
                queue.put_nowait(event)
            except Exception as exc:
                logger.warning(f"[EventBus] Error delivering event to subscriber: {exc}")

    async def subscribe(
        self, transaction_id_filter: Optional[str] = None, max_queue_size: int = 200
    ) -> AsyncGenerator[EventEnvelope, None]:
        """
        Subscribe to the event stream. Yields EventEnvelope instances.
        Cleans up subscriber queue automatically when generator closes/disconnects.
        """
        queue: asyncio.Queue[EventEnvelope] = asyncio.Queue(maxsize=max_queue_size)

        async with self._lock:
            self._subscribers.add(queue)

        logger.info(f"[EventBus] Client subscribed. Active subscribers: {self.subscriber_count}")

        try:
            while True:
                event = await queue.get()
                # Apply transaction_id filter if requested
                if transaction_id_filter:
                    if event.transaction_id and event.transaction_id != transaction_id_filter:
                        queue.task_done()
                        continue
                queue.task_done()
                yield event
        except asyncio.CancelledError:
            logger.info("[EventBus] Subscriber connection cancelled.")
            raise
        finally:
            async with self._lock:
                self._subscribers.discard(queue)
            logger.info(f"[EventBus] Client unsubscribed. Active subscribers: {self.subscriber_count}")


# Global singleton instance for in-process broadcasting
event_bus = EventBus()
