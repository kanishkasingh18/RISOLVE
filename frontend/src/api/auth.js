const TOKEN_KEY = 'risolve_auth_token';
const API_BASE = import.meta.env.VITE_API_BASE || '/api';

export const UserRole = {
  READ_ONLY: 'READ_ONLY',
  RISK_ANALYST: 'RISK_ANALYST',
  RISK_MANAGER: 'RISK_MANAGER',
  RISK_ADMIN: 'RISK_ADMIN',
};

export const ROLE_RANK = {
  READ_ONLY: 1,
  RISK_ANALYST: 2,
  RISK_MANAGER: 3,
  RISK_ADMIN: 4,
};

export const getToken = () => localStorage.getItem(TOKEN_KEY);

export const setToken = (token) => {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
};

export const clearToken = () => {
  localStorage.removeItem(TOKEN_KEY);
};

export const hasRole = (userRole, requiredRole) => {
  const userRank = ROLE_RANK[userRole] || 0;
  const requiredRank = ROLE_RANK[requiredRole] || 99;
  return userRank >= requiredRank;
};

export const loginUser = async (username, password) => {
  const response = await fetch(`${API_BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    const message = errorData.detail?.message || errorData.detail || 'Authentication failed';
    throw new Error(message);
  }

  const data = await response.json();
  setToken(data.access_token);
  return data;
};

export const fetchCurrentUser = async () => {
  const token = getToken();
  if (!token) return null;

  const response = await fetch(`${API_BASE}/auth/me`, {
    headers: {
      'Authorization': `Bearer ${token}`,
    },
  });

  if (!response.ok) {
    clearToken();
    return null;
  }

  return response.json();
};
