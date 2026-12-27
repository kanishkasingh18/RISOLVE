import React, { useEffect, useState } from 'react';
import { useRealtime } from '../realtime/useRealtime';
import { getEventHumanTitle, EVENT_TYPES } from '../realtime/eventTypes';
import { Bell, X, ShieldAlert } from 'lucide-react';
import { SimulatedBadge } from './ui/RiskPrimitives';

export default function LiveNotificationToast() {
  const { lastEvent } = useRealtime();
  const [toasts, setToasts] = useState([]);

  useEffect(() => {
    if (!lastEvent) return;

    const priorityTypes = [
      EVENT_TYPES.HUMAN_DECISION_RECORDED,
      EVENT_TYPES.AI_RECOMMENDATION_OVERRIDDEN,
      EVENT_TYPES.RISK_PATTERN_DETECTED,
      EVENT_TYPES.INVESTIGATION_READY,
    ];

    const isHighSeverity = ['HIGH', 'CRITICAL'].includes(lastEvent.severity);
    const isPriorityType = priorityTypes.includes(lastEvent.event_type);

    if (isHighSeverity || isPriorityType) {
      const toastId = `${lastEvent.event_id}-${Date.now()}`;
      const title = getEventHumanTitle(lastEvent.event_type, lastEvent.payload);

      const newToast = {
        id: toastId,
        title,
        severity: lastEvent.severity,
        transactionId: lastEvent.transaction_id,
        isSimulated: Boolean(lastEvent.payload?.is_simulation || lastEvent.transaction_id?.startsWith('SIM-TX-')),
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };

      setToasts((prev) => [newToast, ...prev.slice(0, 2)]);

      setTimeout(() => {
        setToasts((prev) => prev.filter((t) => t.id !== toastId));
      }, 5000);
    }
  }, [lastEvent]);

  const removeToast = (id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  };

  if (toasts.length === 0) return null;

  return (
    <div className="fixed bottom-5 right-5 z-50 flex flex-col gap-2.5 max-w-sm w-full pointer-events-none">
      {toasts.map((toast) => {
        const isCritical = toast.severity === 'CRITICAL' || toast.severity === 'HIGH';
        return (
          <div
            key={toast.id}
            className="pointer-events-auto bg-white border border-[#E2ECE7] p-3.5 rounded-2xl shadow-lg flex items-start gap-3"
          >
            <div className={`p-2 rounded-xl ${isCritical ? 'bg-rose-50 text-rose-600' : 'bg-emerald-50 text-[#0D5C43]'}`}>
              {isCritical ? <ShieldAlert className="w-4 h-4" /> : <Bell className="w-4 h-4" />}
            </div>

            <div className="flex-1 space-y-1 min-w-0">
              <div className="flex items-center justify-between gap-2">
                <span
                  className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${
                    isCritical
                      ? 'bg-rose-50 text-rose-700 border-rose-200'
                      : 'bg-emerald-50 text-emerald-700 border-emerald-200'
                  }`}
                >
                  {toast.severity}
                </span>
                <span className="text-[10px] font-mono text-[#5A7168]">{toast.timestamp}</span>
              </div>
              <p className="text-xs font-semibold text-[#0F2922] leading-snug">{toast.title}</p>
              {toast.transactionId && (
                <div className="flex items-center gap-1.5 text-[11px] font-mono font-bold text-[#0D5C43]">
                  <span>{toast.transactionId}</span>
                  {toast.isSimulated && <SimulatedBadge />}
                </div>
              )}
            </div>

            <button
              onClick={() => removeToast(toast.id)}
              className="text-[#5A7168] hover:text-[#0F2922] p-1 rounded-lg hover:bg-[#F4F8F6] cursor-pointer"
              aria-label="Dismiss notification"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        );
      })}
    </div>
  );
}
