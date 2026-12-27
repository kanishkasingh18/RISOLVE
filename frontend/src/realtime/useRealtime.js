import { createContext, useContext } from 'react';
import { CONNECTION_STATES } from './eventTypes';

export const RealtimeContext = createContext({
  connectionState: CONNECTION_STATES.DISCONNECTED,
  events: [],
  lastEvent: null,
  demoStatus: null,
  startDemo: async () => {},
  stopDemo: async () => {},
  pauseDemo: async () => {},
  refreshDemoStatus: async () => {},
});

export function useRealtime() {
  return useContext(RealtimeContext);
}
