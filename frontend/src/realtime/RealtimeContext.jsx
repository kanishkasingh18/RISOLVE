import React, { useState, useEffect, useCallback } from 'react';
import { eventStreamClient } from './eventStream';
import { CONNECTION_STATES } from './eventTypes';
import { RealtimeContext } from './useRealtime';
import { fetchDemoStatus, startDemoSimulation, stopDemoSimulation, pauseDemoSimulation } from '../api/api';

export function RealtimeProvider({ children }) {
  const [connectionState, setConnectionState] = useState(CONNECTION_STATES.CONNECTING);
  const [events, setEvents] = useState([]);
  const [lastEvent, setLastEvent] = useState(null);
  const [demoStatus, setDemoStatus] = useState(null);

  const refreshDemoStatus = useCallback(async () => {
    try {
      const status = await fetchDemoStatus();
      setDemoStatus(status);
    } catch (err) {
      console.warn('[RealtimeContext] Could not fetch demo status:', err);
    }
  }, []);

  useEffect(() => {
    // 1. Connect to EventSource stream
    eventStreamClient.connect();

    const unsubState = eventStreamClient.onStateChange((state) => {
      setConnectionState(state);
    });

    const unsubEvent = eventStreamClient.onEvent((evt) => {
      setLastEvent(evt);
      setEvents((prev) => [evt, ...prev.slice(0, 99)]); // Keep last 100 events
    });

    // Initial demo status check
    refreshDemoStatus();

    return () => {
      unsubState();
      unsubEvent();
      eventStreamClient.disconnect();
    };
  }, [refreshDemoStatus]);

  const handleStartDemo = async (interval = 4.0) => {
    try {
      const res = await startDemoSimulation(interval);
      await refreshDemoStatus();
      return res;
    } catch (err) {
      console.error('[RealtimeContext] Failed to start demo:', err);
      throw err;
    }
  };

  const handlePauseDemo = async () => {
    try {
      const res = await pauseDemoSimulation();
      await refreshDemoStatus();
      return res;
    } catch (err) {
      console.error('[RealtimeContext] Failed to pause demo:', err);
      throw err;
    }
  };

  const handleStopDemo = async () => {
    try {
      const res = await stopDemoSimulation();
      await refreshDemoStatus();
      return res;
    } catch (err) {
      console.error('[RealtimeContext] Failed to stop demo:', err);
      throw err;
    }
  };

  return (
    <RealtimeContext.Provider
      value={{
        connectionState,
        events,
        lastEvent,
        demoStatus,
        startDemo: handleStartDemo,
        stopDemo: handleStopDemo,
        pauseDemo: handlePauseDemo,
        refreshDemoStatus,
      }}
    >
      {children}
    </RealtimeContext.Provider>
  );
}
