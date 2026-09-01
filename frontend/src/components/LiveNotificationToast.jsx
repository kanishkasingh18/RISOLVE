import React, { useEffect, useState } from 'react';
import { useRealtime } from '../realtime/RealtimeContext';
import { getEventHumanTitle, SEVERITY_CONFIG, EVENT_TYPES } from '../realtime/eventTypes';
import { Bell, X, ShieldAlert } from 'lucide-react';

export default function LiveNotificationToast() {
  const { lastEvent } = useRealtime();
  const [toasts, setToasts] = useState([]);

  useEffect(() => {
    if (!lastEvent) return;

    // Filter which events warrant a toast notification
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
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };

      setToasts((prev) => [newToast, ...prev.slice(0, 2)]); // Keep max 3 toasts

      // Auto dismiss after 5 seconds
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
        const sevConfig = SEVERITY_CONFIG[toast.severity] || SEVERITY_CONFIG.INFO;

        return (
          <div
            key={toast.id}
            className="pointer-events-auto bg-slate-900/95 border border-slate-800 p-3.5 rounded-2xl shadow-2xl backdrop-blur-md flex items-start gap-3 animate-in slide-in-from-bottom duration-200"
          >
            <div className="p-2 rounded-xl bg-slate-950 border border-slate-800 text-amber-400 mt-0.5">
              {toast.severity === 'CRITICAL' || toast.severity === 'HIGH' ? (
                <ShieldAlert className="w-4 h-4 text-rose-400" />
              ) : (
                <Bell className="w-4 h-4 text-indigo-400" />
              )}
            </div>

            <div className="flex-1 space-y-1">
              <div className="flex items-center justify-between">
                <span className={`text-[10px] font-mono font-bold px-2 py-0.5 rounded border ${sevConfig.badgeClass}`}>
                  {toast.severity}
                </span>
                <span className="text-[10px] font-mono text-slate-500">{toast.timestamp}</span>
              </div>
              <p className="text-xs font-semibold text-slate-100 font-sans leading-snug">{toast.title}</p>
              {toast.transactionId && (
                <div className="text-[10px] font-mono text-indigo-400 font-bold">
                  {toast.transactionId}
                </div>
              )}
            </div>

            <button
              onClick={() => removeToast(toast.id)}
              className="text-slate-400 hover:text-white p-1 rounded-lg hover:bg-slate-800 transition"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        );
      })}
    </div>
  );
}
