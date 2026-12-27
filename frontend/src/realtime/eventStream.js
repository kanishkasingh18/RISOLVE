import { CONNECTION_STATES, EVENT_TYPES } from './eventTypes';
import { getToken } from '../api/auth';

const API_BASE = import.meta.env.VITE_API_BASE || '/api';

export class EventStreamClient {
  constructor(options = {}) {
    this.options = options;
    this.eventSource = null;
    this.connectionState = CONNECTION_STATES.DISCONNECTED;
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 10;
    this.reconnectTimer = null;
    this.heartbeatTimer = null;
    this.onEventCallbacks = new Set();
    this.onStateChangeCallbacks = new Set();
    this.processedEventIds = new Set();
    this.maxEventHistory = 500;
  }

  onStateChange(cb) {
    this.onStateChangeCallbacks.add(cb);
    return () => this.onStateChangeCallbacks.delete(cb);
  }

  onEvent(cb) {
    this.onEventCallbacks.add(cb);
    return () => this.onEventCallbacks.delete(cb);
  }

  _setState(newState) {
    if (this.connectionState !== newState) {
      this.connectionState = newState;
      this.onStateChangeCallbacks.forEach((cb) => cb(newState));
    }
  }

  _resetHeartbeat() {
    if (this.heartbeatTimer) clearTimeout(this.heartbeatTimer);
    // If no ping or event received within 30s, force reconnect
    this.heartbeatTimer = setTimeout(() => {
      console.warn('[EventStream] Heartbeat timeout. Reconnecting...');
      this.reconnect();
    }, 30000);
  }

  connect(transactionId = null) {
    if (this.eventSource) {
      this.disconnect();
    }

    this._setState(this.reconnectAttempts > 0 ? CONNECTION_STATES.RECONNECTING : CONNECTION_STATES.CONNECTING);

    const token = getToken();
    const params = new URLSearchParams();
    if (transactionId) params.append('transaction_id', transactionId);
    if (token) params.append('token', token);

    let url = `${API_BASE}/events/stream`;
    const queryString = params.toString();
    if (queryString) {
      url += `?${queryString}`;
    }

    try {
      this.eventSource = new EventSource(url);

      this.eventSource.onopen = () => {
        this.reconnectAttempts = 0;
        this._setState(CONNECTION_STATES.CONNECTED);
        this._resetHeartbeat();
      };

      const handleIncomingMessage = (e) => {
        this._resetHeartbeat();
        try {
          const eventData = JSON.parse(e.data);
          this._handleEvent(eventData);
        } catch (err) {
          console.warn('[EventStream] Could not parse SSE message:', e.data, err);
        }
      };

      this.eventSource.onmessage = handleIncomingMessage;

      // Backend dispatches named SSE events (event: <EVENT_TYPE>); register listeners for all known types
      Object.values(EVENT_TYPES).forEach((evtType) => {
        this.eventSource.addEventListener(evtType, handleIncomingMessage);
      });
      this.eventSource.onerror = (err) => {
        console.warn('[EventStream] Connection error:', err);
        this.eventSource.close();
        this.eventSource = null;

        if (this.reconnectAttempts < this.maxReconnectAttempts) {
          this.reconnectAttempts++;
          this._setState(CONNECTION_STATES.RECONNECTING);
          const delay = Math.min(1000 * Math.pow(2, this.reconnectAttempts - 1), 16000);
          this.reconnectTimer = setTimeout(() => this.connect(transactionId), delay);
        } else {
          this._setState(CONNECTION_STATES.DEGRADED);
        }
      };
    } catch (err) {
      console.error('[EventStream] Failed to initialize EventSource:', err);
      this._setState(CONNECTION_STATES.DEGRADED);
    }
  }

  _handleEvent(eventData) {
    if (!eventData || !eventData.event_id) return;
    if (this.processedEventIds.has(eventData.event_id)) return; // Deduplication check

    this.processedEventIds.add(eventData.event_id);
    if (this.processedEventIds.size > this.maxEventHistory) {
      const firstKey = this.processedEventIds.values().next().value;
      this.processedEventIds.delete(firstKey);
    }

    this.onEventCallbacks.forEach((cb) => cb(eventData));
  }

  reconnect(transactionId = null) {
    this.disconnect();
    this.connect(transactionId);
  }

  disconnect() {
    if (this.reconnectTimer) clearTimeout(this.reconnectTimer);
    if (this.heartbeatTimer) clearTimeout(this.heartbeatTimer);
    if (this.eventSource) {
      this.eventSource.close();
      this.eventSource = null;
    }
    this._setState(CONNECTION_STATES.DISCONNECTED);
  }
}

export const eventStreamClient = new EventStreamClient();
