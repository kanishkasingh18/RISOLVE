import asyncio
import json
import random
import uuid
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from app.events.schemas import EventType, ActorType, EventSeverity
from app.events.publisher import publish_event
from app.database.session import SessionLocal
from app.models.transaction import Transaction
from app.models.merchant import Merchant
from app.models.customer import Customer
from app.services.risk_scoring import risk_scoring_service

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
                await self._emit_simulated_transaction()
        except asyncio.CancelledError:
            logger.info("[DemoSimulator] Loop task cancelled.")
        except Exception as exc:
            logger.error(f"[DemoSimulator] Error in simulation loop: {exc}")
            self._status = "STOPPED"

    async def _emit_simulated_transaction(self):
        """Persist one synthetic transaction and broadcast its real-time events."""
        self._tx_counter += 1
        sim_id = f"SIM-TX-{datetime.now(timezone.utc).strftime('%H%M%S')}-{uuid.uuid4().hex[:4].upper()}"
        archetype = random.choice(DEMO_ARCHETYPES)
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        now_iso = now.isoformat()

        risk_prob = archetype["risk_probability"]
        predicted_label = 1 if risk_prob >= 0.4 else 0
        try:
            db = SessionLocal()
            try:
                merchant = db.query(Merchant).first()
                if not merchant:
                    merchant = Merchant(
                        merchant_id="SIM-MERCH-001",
                        name=archetype["merchant_name"],
                        category="E-Commerce",
                        city="Mumbai",
                        state="MH",
                        country="IN",
                        business_size="MEDIUM",
                        age_days=365,
                    )
                    db.add(merchant)
                    db.flush()

                customer = db.query(Customer).first()
                if not customer:
                    customer = Customer(
                        customer_id="SIM-CUST-001",
                        age_days=archetype["customer_tenure_days"],
                        city="Mumbai",
                        state="MH",
                        country="IN",
                        account_created_at=now,
                    )
                    db.add(customer)
                    db.flush()

                is_high_risk = archetype["archetype"] in ("ELEVATED_RISK_TRANSACTION", "VELOCITY_ANOMALY_TRANSACTION")
                is_conflict = archetype["archetype"] == "CONFLICTING_EVIDENCE_TRANSACTION"
                tx = Transaction(
                    transaction_id=sim_id,
                    merchant_id=merchant.merchant_id,
                    customer_id=customer.customer_id,
                    timestamp=now,
                    amount=archetype["amount"],
                    currency="INR",
                    payment_method=archetype["payment_method"],
                    payment_status="SUCCESS",
                    device_id=f"DEV-SIM-{self._tx_counter}",
                    device_age_days=1 if is_high_risk else 180,
                    is_new_device=is_high_risk,
                    is_new_payment_instrument=is_high_risk,
                    ip_country="IN",
                    customer_country="IN",
                    merchant_country="IN",
                    location_distance_km=600.0 if is_high_risk else 5.0,
                    transaction_velocity_10m=7 if archetype["archetype"] == "VELOCITY_ANOMALY_TRANSACTION" else 1,
                    transaction_velocity_1h=8 if is_high_risk else 1,
                    customer_transaction_count=20 if is_conflict else 5,
                    customer_success_count=20 if is_conflict else 4,
                    customer_failed_count=0,
                    customer_dispute_count=0,
                    customer_average_amount=250.0,
                    merchant_average_amount=500.0,
                    amount_deviation_ratio=4.8 if (is_high_risk or is_conflict) else 1.0,
                    customer_tenure_days=archetype["customer_tenure_days"],
                    previous_success_rate=1.0 if is_conflict else 0.9,
                    previous_transaction_count=20 if is_conflict else 5,
                    previous_dispute_count=0,
                    merchant_customer_relationship_days=120 if is_conflict else 10,
                    historical_behavior_consistency=0.25 if is_high_risk else 0.9,
                    known_device=not is_high_risk,
                    known_payment_instrument=not is_high_risk,
                    merchant_historical_risk_rate=0.05,
                    historical_risk_rate=0.02,
                    refund_history=0,
                    chargeback_history=0,
                    amount_anomaly_score=0.85 if (is_high_risk or is_conflict) else 0.1,
                    velocity_anomaly_score=0.9 if archetype["archetype"] == "VELOCITY_ANOMALY_TRANSACTION" else 0.1,
                    device_risk_indicator=0.8 if is_high_risk else 0.05,
                    location_anomaly_score=0.75 if is_high_risk else 0.05,
                    payment_instrument_risk=0.7 if is_high_risk else 0.1,
                    behavior_change_score=0.8 if (is_high_risk or is_conflict) else 0.1,
                    hour_of_day=3 if is_high_risk else 14,
                    is_unusual_hour=is_high_risk,
                    risk_label=1 if (is_high_risk or is_conflict) else 0,
                    scenario_type="SIMULATION",
                    risk_reason_codes=json.dumps([archetype["archetype"]]),
                )
                db.add(tx)
                db.commit()
                try:
                    ml_res = risk_scoring_service.predict_transaction(tx)
                    risk_prob = ml_res["risk_probability"]
                    predicted_label = ml_res["predicted_label"]
                except Exception:
                    pass
            finally:
                db.close()
        except Exception as db_exc:
            logger.warning(f"[DemoSimulator] Could not persist simulated transaction: {db_exc}")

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
                "risk_probability": risk_prob,
                "predicted_label": predicted_label,
                "threshold": 0.40,
            },
        )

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


demo_simulator = DemoSimulator()
