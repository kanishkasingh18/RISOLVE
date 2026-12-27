import { getToken, clearToken } from './auth';

const API_BASE = import.meta.env.VITE_API_BASE || '/api';

let onUnauthorizedCallback = null;

export const setOnUnauthorizedCallback = (cb) => {
  onUnauthorizedCallback = cb;
};

const authenticatedFetch = async (url, options = {}) => {
  const token = getToken();
  const headers = {
    ...options.headers,
  };

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const response = await fetch(url, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    clearToken();
    if (onUnauthorizedCallback) {
      onUnauthorizedCallback();
    }
  }

  return response;
};

export const fetchHealthStatus = async () => {
  const response = await authenticatedFetch(`${API_BASE}/health`);
  if (!response.ok) {
    throw new Error('Health check failed');
  }
  return response.json();
};

export const fetchReadinessStatus = async () => {
  const response = await authenticatedFetch(`${API_BASE}/ready`);
  if (!response.ok && response.status !== 503) {
    throw new Error('Readiness check failed');
  }
  return response.json();
};

export const fetchTransactions = async () => {
  const response = await authenticatedFetch(`${API_BASE}/transactions/`);
  if (!response.ok) {
    throw new Error('Failed to fetch transactions');
  }
  return response.json();
};

export const fetchOverviewMetrics = async () => {
  const response = await authenticatedFetch(`${API_BASE}/transactions/overview-metrics`);
  if (!response.ok) {
    throw new Error('Failed to fetch overview metrics');
  }
  return response.json();
};

export const fetchInvestigation = async (transactionId) => {
  const response = await authenticatedFetch(`${API_BASE}/investigations/${transactionId}`);
  if (!response.ok) {
    throw new Error('Failed to fetch investigation');
  }
  return response.json();
};

export const fetchReasoning = async (transactionId) => {
  const response = await authenticatedFetch(`${API_BASE}/reasoning/${transactionId}`);
  if (!response.ok) {
    throw new Error('Failed to fetch AI reasoning');
  }
  return response.json();
};

export const fetchResolution = async (transactionId) => {
  const response = await authenticatedFetch(`${API_BASE}/resolution/${transactionId}`);
  if (!response.ok) {
    throw new Error('Failed to fetch resolution plan');
  }
  return response.json();
};

export const fetchCase = async (transactionId) => {
  const response = await authenticatedFetch(`${API_BASE}/cases/${transactionId}`);
  if (!response.ok) throw new Error('Failed to fetch case');
  return response.json();
};

export const investigateCase = async (transactionId) => {
  const response = await authenticatedFetch(`${API_BASE}/cases/${transactionId}/investigate`, { method: 'POST' });
  if (!response.ok) throw new Error('Failed to start investigation');
  return response.json();
};

export const reviewCase = async (transactionId, note) => {
  const response = await authenticatedFetch(`${API_BASE}/cases/${transactionId}/review`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ note })
  });
  if (!response.ok) throw new Error('Failed to submit review');
  return response.json();
};

export const fetchCaseIntelligence = async (transactionId) => {
  const response = await authenticatedFetch(`${API_BASE}/case-intelligence/${transactionId}`);
  if (!response.ok) {
    throw new Error('Failed to fetch case intelligence');
  }
  return response.json();
};

export const recordHumanDecision = async (transactionId, payload) => {
  const response = await authenticatedFetch(`${API_BASE}/cases/${transactionId}/decision`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));
    const message = errData.detail?.message || errData.detail || 'Failed to record human decision';
    throw new Error(message);
  }
  return response.json();
};

export const recordFinalOutcome = async (transactionId, final_outcome) => {
  const response = await authenticatedFetch(`${API_BASE}/cases/${transactionId}/outcome`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ final_outcome }),
  });
  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));
    const message = errData.detail?.message || errData.detail || 'Failed to record final outcome';
    throw new Error(message);
  }
  return response.json();
};

export const recordFeedback = async (transactionId, payload) => {
  const response = await authenticatedFetch(`${API_BASE}/cases/${transactionId}/feedback`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));
    const message = errData.detail?.message || errData.detail || 'Failed to submit feedback';
    throw new Error(message);
  }
  return response.json();
};

export const fetchAuditTrail = async (transactionId) => {
  const response = await authenticatedFetch(`${API_BASE}/cases/${transactionId}/audit`);
  if (!response.ok) {
    throw new Error('Failed to fetch case audit trail');
  }
  return response.json();
};

export const fetchRiskOpsAnalytics = async () => {
  const response = await authenticatedFetch(`${API_BASE}/risk-operations/analytics`);
  if (!response.ok) {
    throw new Error('Failed to fetch risk operations analytics');
  }
  return response.json();
};

export const askCopilot = async (transactionId, question) => {
  const response = await authenticatedFetch(`${API_BASE}/copilot/${transactionId}/ask`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  });
  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));
    const message = errData.detail?.message || errData.detail || 'Copilot failed to generate a response';
    throw new Error(message);
  }
  return response.json();
};

export const fetchRiskIntelligenceOverview = async (periodDays = null) => {
  const url = periodDays ? `${API_BASE}/risk-intelligence/overview?period_days=${periodDays}` : `${API_BASE}/risk-intelligence/overview`;
  const response = await authenticatedFetch(url);
  if (!response.ok) throw new Error('Failed to fetch risk intelligence overview');
  return response.json();
};

export const fetchRiskIntelligenceTrends = async (periodDays = 30) => {
  const response = await authenticatedFetch(`${API_BASE}/risk-intelligence/trends?period_days=${periodDays}`);
  if (!response.ok) throw new Error('Failed to fetch risk intelligence trends');
  return response.json();
};

export const fetchRiskIntelligenceSignals = async (periodDays = null) => {
  const url = periodDays ? `${API_BASE}/risk-intelligence/signals?period_days=${periodDays}` : `${API_BASE}/risk-intelligence/signals`;
  const response = await authenticatedFetch(url);
  if (!response.ok) throw new Error('Failed to fetch risk intelligence signals');
  return response.json();
};

export const fetchMerchantRiskIntelligence = async (periodDays = null) => {
  const url = periodDays ? `${API_BASE}/risk-intelligence/merchants?period_days=${periodDays}` : `${API_BASE}/risk-intelligence/merchants`;
  const response = await authenticatedFetch(url);
  if (!response.ok) throw new Error('Failed to fetch merchant risk intelligence');
  return response.json();
};

export const fetchCustomerPatternAnalytics = async (periodDays = null) => {
  const url = periodDays ? `${API_BASE}/risk-intelligence/customers?period_days=${periodDays}` : `${API_BASE}/risk-intelligence/customers`;
  const response = await authenticatedFetch(url);
  if (!response.ok) throw new Error('Failed to fetch customer pattern analytics');
  return response.json();
};

export const fetchAIvsHumanIntelligence = async (periodDays = null) => {
  const url = periodDays ? `${API_BASE}/risk-intelligence/ai-vs-human?period_days=${periodDays}` : `${API_BASE}/risk-intelligence/ai-vs-human`;
  const response = await authenticatedFetch(url);
  if (!response.ok) throw new Error('Failed to fetch AI vs Human intelligence');
  return response.json();
};

export const fetchEmergingRiskPatterns = async (periodDays = 30) => {
  const response = await authenticatedFetch(`${API_BASE}/risk-intelligence/emerging-patterns?period_days=${periodDays}`);
  if (!response.ok) throw new Error('Failed to fetch emerging risk patterns');
  return response.json();
};

export const fetchDemoStatus = async () => {
  const response = await authenticatedFetch(`${API_BASE}/demo/status`);
  if (!response.ok) throw new Error('Failed to fetch demo simulator status');
  return response.json();
};

export const startDemoSimulation = async (intervalSeconds = 4.0) => {
  const response = await authenticatedFetch(`${API_BASE}/demo/start?interval_seconds=${intervalSeconds}`, { method: 'POST' });
  if (!response.ok) throw new Error('Failed to start demo simulation');
  return response.json();
};

export const pauseDemoSimulation = async () => {
  const response = await authenticatedFetch(`${API_BASE}/demo/pause`, { method: 'POST' });
  if (!response.ok) throw new Error('Failed to pause demo simulation');
  return response.json();
};

export const stopDemoSimulation = async () => {
  const response = await authenticatedFetch(`${API_BASE}/demo/stop`, { method: 'POST' });
  if (!response.ok) throw new Error('Failed to stop demo simulation');
  return response.json();
};
