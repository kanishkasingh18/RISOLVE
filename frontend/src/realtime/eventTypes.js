export const EVENT_TYPES = {
  TRANSACTION_RECEIVED: 'TRANSACTION_RECEIVED',
  RISK_SCORE_GENERATED: 'RISK_SCORE_GENERATED',
  INVESTIGATION_STARTED: 'INVESTIGATION_STARTED',
  INVESTIGATION_READY: 'INVESTIGATION_READY',
  AI_ASSESSMENT_GENERATED: 'AI_ASSESSMENT_GENERATED',
  RESOLUTION_PREPARED: 'RESOLUTION_PREPARED',
  CASE_STATUS_CHANGED: 'CASE_STATUS_CHANGED',
  HUMAN_DECISION_RECORDED: 'HUMAN_DECISION_RECORDED',
  AI_RECOMMENDATION_OVERRIDDEN: 'AI_RECOMMENDATION_OVERRIDDEN',
  FINAL_OUTCOME_RECORDED: 'FINAL_OUTCOME_RECORDED',
  FEEDBACK_SUBMITTED: 'FEEDBACK_SUBMITTED',
  COPILOT_QUERY_COMPLETED: 'COPILOT_QUERY_COMPLETED',
  RISK_PATTERN_DETECTED: 'RISK_PATTERN_DETECTED',
  SYSTEM_HEALTH_CHANGED: 'SYSTEM_HEALTH_CHANGED',
};

export const CONNECTION_STATES = {
  CONNECTED: 'CONNECTED',
  CONNECTING: 'CONNECTING',
  RECONNECTING: 'RECONNECTING',
  DISCONNECTED: 'DISCONNECTED',
  DEGRADED: 'DEGRADED',
};

export const SEVERITY_CONFIG = {
  INFO: {
    label: 'INFO',
    badgeClass: 'bg-slate-800 text-slate-300 border-slate-700',
    dotClass: 'bg-blue-400',
  },
  WARNING: {
    label: 'WARNING',
    badgeClass: 'bg-amber-500/10 text-amber-400 border-amber-500/20',
    dotClass: 'bg-amber-400',
  },
  HIGH: {
    label: 'HIGH RISK',
    badgeClass: 'bg-orange-500/10 text-orange-400 border-orange-500/20',
    dotClass: 'bg-orange-500',
  },
  CRITICAL: {
    label: 'CRITICAL',
    badgeClass: 'bg-rose-500/10 text-rose-400 border-rose-500/20',
    dotClass: 'bg-rose-500 animate-pulse',
  },
};

export const getEventHumanTitle = (eventType, payload = {}) => {
  switch (eventType) {
    case EVENT_TYPES.TRANSACTION_RECEIVED:
      return payload.is_simulation
        ? `Synthetic transaction received (${payload.payment_method || 'UPI'})`
        : 'New transaction received';
    case EVENT_TYPES.RISK_SCORE_GENERATED:
      return `ML Risk score calculated: ${(payload.risk_probability * 100).toFixed(0)}%`;
    case EVENT_TYPES.INVESTIGATION_STARTED:
      return 'Investigation workflow initiated';
    case EVENT_TYPES.INVESTIGATION_READY:
      return 'Evidence package ready for review';
    case EVENT_TYPES.AI_ASSESSMENT_GENERATED:
      return 'AI Risk Reasoning generated';
    case EVENT_TYPES.RESOLUTION_PREPARED:
      return 'Resolution recommendation prepared';
    case EVENT_TYPES.CASE_STATUS_CHANGED:
      return `Case status: ${payload.new_status || 'Updated'}`;
    case EVENT_TYPES.HUMAN_DECISION_RECORDED:
      return `Human Reviewer decision: ${payload.human_decision}`;
    case EVENT_TYPES.AI_RECOMMENDATION_OVERRIDDEN:
      return `AI recommendation overridden by human reviewer`;
    case EVENT_TYPES.FINAL_OUTCOME_RECORDED:
      return `Final case outcome set to ${payload.final_outcome}`;
    case EVENT_TYPES.FEEDBACK_SUBMITTED:
      return 'Reviewer feedback recorded';
    case EVENT_TYPES.COPILOT_QUERY_COMPLETED:
      return 'Copilot inquiry completed';
    case EVENT_TYPES.RISK_PATTERN_DETECTED:
      return 'Emerging risk pattern detected';
    case EVENT_TYPES.SYSTEM_HEALTH_CHANGED:
      return 'System connection established';
    default:
      return eventType.replace(/_/g, ' ');
  }
};
