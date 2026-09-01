"""
Phase 8 — Case Intelligence Service

Deterministic, explainable case-level decision support.
All computations are rule-based (no LLM). Every component is documented and testable.
"""

import math
from typing import List, Optional
from sqlalchemy.orm import Session

from app.models.transaction import Transaction
from app.schemas.investigation import InvestigationCase, EvidenceItem
from app.schemas.reasoning import RiskReasoningResult
from app.schemas.case_intelligence import (
    CaseIntelligenceResponse,
    EvidenceImportance,
    MissingEvidenceAction,
    SimilarCaseSummary,
    SimilarCasesResult,
)
from app.services.investigation import build_investigation_case
from app.services.risk_reasoning import reason_about_case


# ═══════════════════════════════════════════════════════════════════
# FEATURE 1 — CASE PRIORITY SCORE (0–100)
# ═══════════════════════════════════════════════════════════════════
#
# Each component is normalized to [0, 1] and multiplied by its weight.
# Sum is clamped to [0, 100].
#
# | Component                | Weight | Rationale                                  |
# |--------------------------|--------|--------------------------------------------|
# | ML risk probability      |   25   | Core detection signal                      |
# | Amount exposure          |   15   | Potential financial loss                    |
# | Risk evidence strength   |   15   | More/stronger signals = higher priority     |
# | Trust evidence deficit   |   10   | Fewer trust signals = higher priority       |
# | Conflict penalty         |   10   | Conflict demands human attention            |
# | Evidence incompleteness  |   10   | More gaps = higher priority                 |
# | Customer tenure inverse  |    5   | Newer customer = higher priority            |
# | Dispute history          |    5   | Past disputes elevate priority              |
# | Behavioral anomaly       |    5   | Unusual behavior elevates priority          |

_SEVERITY_WEIGHT = {"high": 1.0, "medium": 0.7, "low": 0.4}

# Max expected risk evidence items (for normalization)
_MAX_RISK_EVIDENCE = 6
# Max expected trust evidence items
_MAX_TRUST_EVIDENCE = 7
# Amount cap for normalization (INR)
_AMOUNT_CAP = 50000.0


def calculate_priority_score(
    ml_prob: float,
    amount: float,
    risk_evidence: List[EvidenceItem],
    trust_evidence: List[EvidenceItem],
    conflicting: bool,
    missing_count: int,
    total_evidence_count: int,
    customer_tenure_days: int,
    previous_dispute_count: int,
    behavior_consistency: float,
) -> float:
    """Returns a deterministic case priority score in [0, 100]."""

    # 1. ML risk probability (weight 25)
    c_ml = min(max(ml_prob, 0.0), 1.0) * 25.0

    # 2. Amount exposure (weight 15)
    c_amount = min(amount / _AMOUNT_CAP, 1.0) * 15.0

    # 3. Risk evidence strength (weight 15)
    risk_strength = sum(_SEVERITY_WEIGHT.get(e.severity, 0.5) for e in risk_evidence)
    c_risk = min(risk_strength / _MAX_RISK_EVIDENCE, 1.0) * 15.0

    # 4. Trust evidence deficit (weight 10): fewer trust signals = higher priority
    trust_strength = sum(_SEVERITY_WEIGHT.get(e.severity, 0.5) for e in trust_evidence)
    c_trust_deficit = max(1.0 - trust_strength / _MAX_TRUST_EVIDENCE, 0.0) * 10.0

    # 5. Conflict penalty (weight 10)
    c_conflict = 10.0 if conflicting else 0.0

    # 6. Evidence incompleteness (weight 10)
    if total_evidence_count > 0:
        c_incomplete = (missing_count / total_evidence_count) * 10.0
    else:
        c_incomplete = 5.0  # default mid if unknown

    # 7. Customer tenure inverse (weight 5)
    c_tenure = max(1.0 - min(customer_tenure_days / 365.0, 1.0), 0.0) * 5.0

    # 8. Dispute history (weight 5)
    c_disputes = min(previous_dispute_count / 3.0, 1.0) * 5.0

    # 9. Behavioral anomaly (weight 5)
    c_behavior = max(1.0 - min(max(behavior_consistency, 0.0), 1.0), 0.0) * 5.0

    score = c_ml + c_amount + c_risk + c_trust_deficit + c_conflict + c_incomplete + c_tenure + c_disputes + c_behavior
    return round(min(max(score, 0.0), 100.0), 1)


def priority_level(score: float) -> str:
    if score >= 75:
        return "CRITICAL"
    elif score >= 50:
        return "HIGH"
    elif score >= 25:
        return "MEDIUM"
    return "LOW"


# ═══════════════════════════════════════════════════════════════════
# FEATURE 2 — CASE ATTENTION EXPLANATION
# ═══════════════════════════════════════════════════════════════════

def build_attention_summary(
    ml_prob: float,
    amount: float,
    risk_evidence: List[EvidenceItem],
    trust_evidence: List[EvidenceItem],
    conflicting: bool,
    missing_count: int,
    customer_tenure_days: int,
    previous_dispute_count: int,
    behavior_consistency: float,
) -> str:
    """Deterministic, human-readable explanation of why this case needs attention."""
    parts = []

    # High ML score
    if ml_prob >= 0.6:
        parts.append(f"The ML model assigned a high risk probability of {ml_prob:.0%}")
    elif ml_prob >= 0.4:
        parts.append(f"The ML model assigned a moderate risk probability of {ml_prob:.0%}")

    # Amount
    if amount >= 25000:
        parts.append(f"the transaction amount of ₹{amount:,.0f} represents significant financial exposure")
    elif amount >= 10000:
        parts.append(f"the transaction involves a notable amount of ₹{amount:,.0f}")

    # Risk evidence
    high_risk = [e for e in risk_evidence if e.severity == "high"]
    if len(high_risk) >= 2:
        types = " and ".join(e.type.replace("_", " ") for e in high_risk[:3])
        parts.append(f"multiple high-severity risk signals were detected ({types})")
    elif len(risk_evidence) >= 1:
        parts.append(f"{len(risk_evidence)} risk signal(s) were identified")

    # Trust evidence (counterweight)
    high_trust = [e for e in trust_evidence if e.severity == "high"]
    if len(high_trust) >= 3:
        parts.append("the customer has strong established trust evidence including a long history and high success rate")
    elif len(trust_evidence) >= 1:
        parts.append(f"{len(trust_evidence)} trust signal(s) provide some counter-evidence")

    # Conflict
    if conflicting:
        parts.append("the evidence is conflicting — risk and trust signals point in opposite directions, requiring human judgement")

    # Missing evidence
    if missing_count >= 2:
        parts.append(f"{missing_count} pieces of evidence are unavailable, limiting the system's ability to make a confident assessment")

    # Disputes
    if previous_dispute_count > 0:
        parts.append(f"the customer has {previous_dispute_count} previous dispute(s) on record")

    # Low tenure
    if customer_tenure_days < 30:
        parts.append("the customer account is very new, which limits historical context")

    # Behavioral anomaly
    if behavior_consistency < 0.5:
        parts.append("the transaction deviates significantly from the customer's established behavioral patterns")

    if not parts:
        return "This case does not exhibit significant risk indicators. Standard monitoring is sufficient."

    # Join into a readable paragraph
    summary = parts[0].capitalize()
    for p in parts[1:]:
        summary += ". " + p.capitalize()
    summary += "."

    return summary


# ═══════════════════════════════════════════════════════════════════
# FEATURE 3 — EVIDENCE IMPORTANCE RANKING
# ═══════════════════════════════════════════════════════════════════
#
# Static base importance weights by evidence type.
# Rationale: weights reflect how directly each signal relates to fraud.
#
# Risk evidence weights:
#   amount_anomaly:          90 — Direct financial deviation is the strongest fraud signal
#   velocity_anomaly:        85 — Rapid transactions often indicate account takeover
#   location_anomaly:        80 — Geographic impossibility is a strong indicator
#   device_risk:             75 — Compromised/emulated device is a strong indicator
#   new_device:              50 — New device is concerning but common for legitimate users
#   new_payment_instrument:  45 — New instrument is mildly concerning
#
# Trust evidence weights:
#   no_previous_disputes:    85 — Clean dispute history is the strongest trust signal
#   high_success_rate:       80 — Consistent success indicates legitimate behavior
#   long_customer_history:   75 — Tenure provides historical validation
#   stable_behavior:         70 — Consistent patterns reduce risk
#   known_device:            55 — Familiar device increases confidence
#   known_payment_instrument:50 — Known payment instrument is mildly reassuring
#   established_merchant_relationship: 45 — Established relationship with merchant

_EVIDENCE_BASE_WEIGHT = {
    # Risk
    "amount_anomaly": 90,
    "velocity_anomaly": 85,
    "location_anomaly": 80,
    "device_risk": 75,
    "new_device": 50,
    "new_payment_instrument": 45,
    # Trust
    "no_previous_disputes": 85,
    "high_success_rate": 80,
    "long_customer_history": 75,
    "stable_behavior": 70,
    "known_device": 55,
    "known_payment_instrument": 50,
    "established_merchant_relationship": 45,
}

_SEVERITY_MULTIPLIER = {"high": 1.0, "medium": 0.8, "low": 0.6}


def rank_evidence(evidence_list: List[EvidenceItem]) -> List[EvidenceImportance]:
    """Rank evidence items by deterministic importance score."""
    scored = []
    for ev in evidence_list:
        base = _EVIDENCE_BASE_WEIGHT.get(ev.type, 40)
        multiplier = _SEVERITY_MULTIPLIER.get(ev.severity, 0.7)
        importance = round(base * multiplier, 1)
        scored.append(EvidenceImportance(
            type=ev.type,
            severity=ev.severity,
            importance_score=importance,
            rank=0,  # will be set after sorting
            description=ev.description,
            value=ev.value,
        ))

    scored.sort(key=lambda x: x.importance_score, reverse=True)
    for i, item in enumerate(scored):
        item.rank = i + 1

    return scored


# ═══════════════════════════════════════════════════════════════════
# FEATURE 4 — MISSING EVIDENCE → NEXT BEST ACTION
# ═══════════════════════════════════════════════════════════════════

_MISSING_EVIDENCE_MAP = {
    "customer_confirmation_unavailable": {
        "why_it_matters": "Customer confirmation could help resolve conflicting risk and trust signals and validate whether the account holder initiated this transaction.",
        "recommended_next_action": "REQUEST_CUSTOMER_VERIFICATION",
    },
    "additional_authentication_logs_unavailable": {
        "why_it_matters": "Authentication logs could confirm the legitimacy of the device and session used for this transaction.",
        "recommended_next_action": "REVIEW_AUTHENTICATION_LOGS",
    },
    "merchant_delivery_proof_unavailable": {
        "why_it_matters": "Delivery or fulfillment proof could confirm whether the transaction resulted in a legitimate exchange of goods or services.",
        "recommended_next_action": "REQUEST_MERCHANT_DELIVERY_PROOF",
    },
}


def build_missing_evidence_actions(missing_list: List[str]) -> List[MissingEvidenceAction]:
    """Enrich each missing evidence item with rationale and recommended action."""
    actions = []
    for item in missing_list:
        info = _MISSING_EVIDENCE_MAP.get(item, {
            "why_it_matters": "This information could provide additional context for the case.",
            "recommended_next_action": "GATHER_ADDITIONAL_INFORMATION",
        })
        actions.append(MissingEvidenceAction(
            missing_info=item,
            why_it_matters=info["why_it_matters"],
            recommended_next_action=info["recommended_next_action"],
        ))
    return actions


# ═══════════════════════════════════════════════════════════════════
# FEATURE 5 — HISTORICAL SIMILAR CASES
# ═══════════════════════════════════════════════════════════════════
#
# Algorithm: Standardized Euclidean distance over 8 numeric features.
# CRITICAL TEMPORAL GUARD: Only transactions with timestamp < current are used.

_SIMILARITY_FEATURES = [
    "amount_deviation_ratio",
    "transaction_velocity_1h",
    "device_risk_indicator",
    "location_anomaly_score",
    "payment_instrument_risk",
    "behavior_change_score",
    "historical_behavior_consistency",
    "customer_tenure_days",
]

# Normalization ranges (approximate from domain knowledge of synthetic data)
_FEATURE_RANGES = {
    "amount_deviation_ratio": (0.0, 10.0),
    "transaction_velocity_1h": (0, 15),
    "device_risk_indicator": (0.0, 1.0),
    "location_anomaly_score": (0.0, 1.0),
    "payment_instrument_risk": (0.0, 1.0),
    "behavior_change_score": (0.0, 1.0),
    "historical_behavior_consistency": (0.0, 1.0),
    "customer_tenure_days": (0, 730),  # ~2 years
}

_MAX_SIMILAR = 10


def _normalize(value: float, min_val: float, max_val: float) -> float:
    rng = max_val - min_val
    if rng == 0:
        return 0.0
    return min(max((value - min_val) / rng, 0.0), 1.0)


def _feature_vector(tx: Transaction) -> List[float]:
    vec = []
    for feat in _SIMILARITY_FEATURES:
        raw = getattr(tx, feat, 0.0)
        lo, hi = _FEATURE_RANGES[feat]
        vec.append(_normalize(float(raw), lo, hi))
    return vec


def _euclidean_distance(a: List[float], b: List[float]) -> float:
    return math.sqrt(sum((ai - bi) ** 2 for ai, bi in zip(a, b)))


def find_similar_cases(db: Session, transaction: Transaction) -> SimilarCasesResult:
    """
    Find historical transactions similar to the given one.
    TEMPORAL GUARD: Only transactions with timestamp strictly before the current transaction.
    """
    historical = (
        db.query(Transaction)
        .filter(Transaction.timestamp < transaction.timestamp)
        .filter(Transaction.transaction_id != transaction.transaction_id)
        .all()
    )

    if not historical:
        return SimilarCasesResult(
            total=0,
            legitimate_count=0,
            risky_count=0,
            historical_risky_rate_pct=0.0,
            cases=[],
            summary="No historical transactions available for comparison.",
        )

    target_vec = _feature_vector(transaction)
    scored = []
    for h_tx in historical:
        h_vec = _feature_vector(h_tx)
        dist = _euclidean_distance(target_vec, h_vec)
        similarity = 1.0 / (1.0 + dist)
        scored.append((h_tx, h_vec, similarity))

    scored.sort(key=lambda x: x[2], reverse=True)
    top = scored[:_MAX_SIMILAR]

    cases = []
    for tx, h_vec, sim in top:
        # Determine top 2 most matching features for similarity_reason
        feature_diffs = []
        for feat, val_target, val_hist in zip(_SIMILARITY_FEATURES, target_vec, h_vec):
            diff = abs(val_target - val_hist)
            feature_diffs.append((feat, diff))
        feature_diffs.sort(key=lambda x: x[1])
        top_matching = [f[0].replace("_", " ") for f in feature_diffs[:2]]
        reason = f"Similar {top_matching[0]} & {top_matching[1]}"

        ts_str = tx.timestamp.strftime("%Y-%m-%d %H:%M") if hasattr(tx.timestamp, "strftime") else str(tx.timestamp)

        cases.append(
            SimilarCaseSummary(
                transaction_id=tx.transaction_id,
                similarity_score=round(sim, 3),
                risk_label=tx.risk_label,
                amount=tx.amount,
                scenario_type=tx.scenario_type,
                timestamp=ts_str,
                similarity_reason=reason,
            )
        )

    legitimate = sum(1 for c in cases if c.risk_label == 0)
    risky = sum(1 for c in cases if c.risk_label == 1)
    risky_rate_pct = round((risky / len(cases)) * 100, 1) if cases else 0.0

    summary = f"Among {len(cases)} similar historical transactions, {legitimate} were legitimate and {risky} were risky ({risky_rate_pct}% risky rate)."

    return SimilarCasesResult(
        total=len(cases),
        legitimate_count=legitimate,
        risky_count=risky,
        historical_risky_rate_pct=risky_rate_pct,
        cases=cases,
        summary=summary,
    )


# ═══════════════════════════════════════════════════════════════════
# MAIN ORCHESTRATOR
# ═══════════════════════════════════════════════════════════════════

def build_case_intelligence(db: Session, transaction_id: str) -> Optional[CaseIntelligenceResponse]:
    """
    Orchestrate Phase 2 + 3 + 4 data into a single Case Intelligence response.
    Reuses existing services — does NOT duplicate business logic.
    """
    # Fetch raw transaction for similarity and priority inputs
    transaction = db.query(Transaction).filter(Transaction.transaction_id == transaction_id).first()
    if not transaction:
        return None

    # Phase 3 — Investigation
    case = build_investigation_case(db, transaction_id)
    if not case:
        return None

    # Phase 4 — Reasoning
    reasoning = reason_about_case(case)

    ml_prob = case.risk_assessment.risk_probability

    # ── Feature 1: Priority Score ──
    available_count = len(case.risk_evidence) + len(case.trust_evidence) + 2
    missing_count = len(case.missing_evidence)
    total_count = available_count + missing_count

    score = calculate_priority_score(
        ml_prob=ml_prob,
        amount=transaction.amount,
        risk_evidence=case.risk_evidence,
        trust_evidence=case.trust_evidence,
        conflicting=case.conflicting_evidence,
        missing_count=missing_count,
        total_evidence_count=total_count,
        customer_tenure_days=transaction.customer_tenure_days,
        previous_dispute_count=transaction.previous_dispute_count,
        behavior_consistency=transaction.historical_behavior_consistency,
    )
    level = priority_level(score)

    # ── Feature 2: Attention Summary ──
    summary = build_attention_summary(
        ml_prob=ml_prob,
        amount=transaction.amount,
        risk_evidence=case.risk_evidence,
        trust_evidence=case.trust_evidence,
        conflicting=case.conflicting_evidence,
        missing_count=missing_count,
        customer_tenure_days=transaction.customer_tenure_days,
        previous_dispute_count=transaction.previous_dispute_count,
        behavior_consistency=transaction.historical_behavior_consistency,
    )

    # ── Feature 3: Evidence Ranking ──
    ranked_risk = rank_evidence(case.risk_evidence)
    ranked_trust = rank_evidence(case.trust_evidence)

    # ── Feature 4: Missing Evidence Actions ──
    missing_actions = build_missing_evidence_actions(case.missing_evidence)

    # ── Feature 5: Historical Similarity ──
    similar = find_similar_cases(db, transaction)
    historical_summary = (
        f"{similar.total} similar historical cases identified: "
        f"{similar.legitimate_count} legitimate, {similar.risky_count} risky. "
        f"Historical risky rate: {similar.historical_risky_rate_pct}%."
    )

    # ── Evidence Completeness ──
    if total_count > 0:
        completeness_pct = round((available_count / total_count) * 100, 1)
    else:
        completeness_pct = 0.0

    return CaseIntelligenceResponse(
        transaction_id=transaction_id,
        ml_risk_probability=ml_prob,
        case_priority_score=score,
        priority_level=level,
        attention_summary=summary,
        top_risk_evidence=ranked_risk,
        top_trust_evidence=ranked_trust,
        conflicting_evidence=case.conflicting_evidence,
        evidence_completeness_pct=completeness_pct,
        missing_evidence_actions=missing_actions,
        similar_cases=similar,
        historical_case_summary=historical_summary,
        recommended_next_step=reasoning.recommended_next_step,
    )
