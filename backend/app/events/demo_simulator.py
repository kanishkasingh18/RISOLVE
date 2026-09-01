import asyncio
import random
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from app.events.schemas import EventType, ActorType, EventSeverity
from app.events.publisher import publish_event

logger = logging.getLogger("risolve.demo_simulator")

# Synthetic transaction archetypes for controlled demo streaming
DEMO_ARCHETYPES = [
    {
        "archetype": "NORMAL_TRANSACTION",
        "description": "Standard low-value domestic purchase",
        "amount": 45.50,
        "risk_probability": 0.08,
        "severity": EventSeverity.INFO.value,
        "payment_method": "UPI",
        "merchant_name": "CloudRetail Store",
        "customer_tenure_days": 180,
    },
    {
        "archetype": "ELEVATED_RISK_TRANSACTION",
        "description": "High value payment from unrecognized device at 3 AM",
        "amount": 2450.00,
        "risk_probability": 0.84,
        "severity": EventSeverity.HIGH.value,
        "payment_method": "CREDIT_CARD",
        "merchant_name": "TechMart Electronics",
        "customer_tenure_days": 12,
    },
    {
        "archetype": "CONFLICTING_EVIDENCE_TRANSACTION",
        "description": "High ML risk score counterbalanced by 350+ days clean tenure",
        "amount": 1200.00,
        "risk_probability": 0.82,
        "severity": EventSeverity.WARNING.value,
        "payment_method": "NET_BANKING",
        "merchant_name": "Global Travel Corp",
        "customer_tenure_days": 350,
    },
    {
        "archetype": "HIGH_VALUE_LEGITIMATE_TRANSACTION",
        "description": "Premium customer high-value purchase with zero disputes",
        "amount": 4999.00,
        "risk_probability": 0.18,
        "severity": EventSeverity.INFO.value,
        "payment_method": "CREDIT_CARD",
        "merchant_name": "Luxury Retail India",
        "customer_tenure_days": 720,
    },
    {
        "archetype": "VELOCITY_ANOMALY_TRANSACTION",
        "description": "Rapid succession payments detected (7 txns in 10 minutes)",
        "amount": 890.00,
        "risk_probability": 0.91,
        "severity": EventSeverity.CRITICAL.value,
        "payment_method": "UPI",
        "merchant_name": "Digital Games Ltd",
        "customer_tenure_days": 45,
    },
]


class DemoSimulator:
    """
    Controlled development transaction simulator.
    Streams realistic synthetic events without altering baseline database state.
    """

    def __init__(self):
        self._task: Optional[asyncio.Task] = None
        self._status: str = "STOPPED"  # STOPPED, RUNNING, PAUSED
        self._events_generated: int = 0
        self._last_event_timestamp: Optional[str] = None
        self._interval_seconds: float = 4.0
        self._tx_counter: int = 1000

    @property
    def status(self) -> str:
        return self._status

    @property
    def events_generated(self) -> int:
        return self._events_generated

    def get_status_dict(self) -> Dict[str, Any]:
        return {
            "status": self._status,
            "events_generated": self._events_generated,
            "last_event_timestamp": self._last_event_timestamp,
            "interval_seconds": self._interval_seconds,
            "environment": "DEMO / SIMULATION MODE",
            "is_active": self._status == "RUNNING",
        }

    async def start(self, interval_seconds: float = 4.0) -> Dict[str, Any]:
        """Start or resume demo transaction simulation."""
        self._interval_seconds = interval_seconds
        if self._status == "RUNNING" and self._task and not self._task.done():
            return self.get_status_dict()

        self._status = "RUNNING"
        self._task = asyncio.create_task(self._run_loop())
        logger.info("[DemoSimulator] Started transaction simulation loop.")
        return self.get_status_dict()

    async def pause(self) -> Dict[str, Any]:
        """Pause demo transaction simulation."""
        if self._status == "RUNNING":
            self._status = "PAUSED"
            logger.info("[DemoSimulator] Paused simulation loop.")
        return self.get_status_dict()

    async def stop(self) -> Dict[str, Any]:
        """Stop demo transaction simulation."""
        self._status = "STOPPED"
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self._task = None
        logger.info("[DemoSimulator] Stopped transaction simulation loop.")
        return self.get_status_dict()

    async def _run_loop(self):
        """Internal background loop generating simulated events."""
        try:
            while self._status == "RUNNING":
                await asyncio.sleep(self._interval_seconds)
                if self._status != "RUNNING":
                    break

                self._tx_counter += 1
                sim_id = f"SIM-TX-{self._tx_counter}"
                archetype = random.choice(DEMO_ARCHETYPES)
                now_iso = datetime.now(timezone.utc).isoformat()

                self._events_generated += 1
                self._last_event_timestamp = now_iso

                # Step 1: Broadcast TRANSACTION_RECEIVED
                await publish_event(
                    event_type=EventType.TRANSACTION_RECEIVED.value,
                    transaction_id=sim_id,
                    actor_type=ActorType.SYSTEM.value,
                    severity=archetype["severity"],
                    payload={
                        "is_simulation": True,
                        "archetype": archetype["archetype"],
                        "description": archetype["description"],
                        "amount": archetype["amount"],
                        "currency": "INR",
                        "merchant_name": archetype["merchant_name"],
                        "payment_method": archetype["payment_method"],
                        "simulated_at": now_iso,
                    },
                )

                # Brief delay before risk scoring event
                await asyncio.sleep(0.3)

                # Step 2: Broadcast RISK_SCORE_GENERATED
                await publish_event(
                    event_type=EventType.RISK_SCORE_GENERATED.value,
                    transaction_id=sim_id,
                    actor_type=ActorType.AI.value,
                    severity=archetype["severity"],
                    payload={
                        "is_simulation": True,
                        "archetype": archetype["archetype"],
                        "risk_probability": archetype["risk_probability"],
                        "predicted_label": 1 if archetype["risk_probability"] >= 0.4 else 0,
                        "threshold": 0.40,
                    },
                )

                # If elevated or velocity risk, emit pattern / investigation events
                if archetype["archetype"] in ["ELEVATED_RISK_TRANSACTION", "VELOCITY_ANOMALY_TRANSACTION"]:
                    await asyncio.sleep(0.3)
                    await publish_event(
                        event_type=EventType.INVESTIGATION_STARTED.value,
                        transaction_id=sim_id,
                        actor_type=ActorType.SYSTEM.value,
                        severity=EventSeverity.WARNING.value,
                        payload={
                            "is_simulation": True,
                            "archetype": archetype["archetype"],
                            "queue_status": "INVESTIGATING",
                        },
                    )

        except asyncio.CancelledError:
            logger.info("[DemoSimulator] Loop task cancelled.")
        except Exception as exc:
            logger.error(f"[DemoSimulator] Error in simulation loop: {exc}")
            self._status = "STOPPED"


demo_simulator = DemoSimulator()
