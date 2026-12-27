import React, { useState } from 'react';
import { useRealtime } from '../realtime/useRealtime';
import { UserRole, hasRole } from '../api/auth';
import { Play, Pause, Square, Zap, Lock } from 'lucide-react';

export default function DemoSimulationControl({ currentUser }) {
  const { demoStatus, startDemo, pauseDemo, stopDemo } = useRealtime();
  const [loadingAction, setLoadingAction] = useState(false);
  const [actionError, setActionError] = useState(null);

  const isAdmin = hasRole(currentUser?.role, UserRole.RISK_ADMIN);
  const status = demoStatus?.status || 'STOPPED';
  const isRunning = status === 'RUNNING';
  const isPaused = status === 'PAUSED';

  const handleAction = async (actionFn) => {
    if (!isAdmin) return;
    setLoadingAction(true);
    setActionError(null);
    try {
      await actionFn();
    } catch (err) {
      setActionError(err.message || 'Failed to update simulator state.');
    } finally {
      setLoadingAction(false);
    }
  };

  return (
    <div className="bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <div className="p-2 bg-amber-50 border border-amber-200 rounded-xl text-amber-600">
            <Zap className="w-4 h-4" />
          </div>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h3 className="text-sm font-bold text-[#0F2922]">Live Transaction Simulator</h3>
              <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-teal-50 text-teal-700 border border-teal-200">
                SIMULATION MODE
              </span>
            </div>
            <p className="text-xs text-[#5A7168]">
              Generates synthetic transactions (tagged SIM) and streams live SSE events into the queue.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 font-mono text-xs">
          <span
            className={`w-2.5 h-2.5 rounded-full ${
              isRunning ? 'bg-emerald-500 animate-ping' : isPaused ? 'bg-amber-500' : 'bg-slate-400'
            }`}
          />
          <span
            className={`font-bold text-xs uppercase ${
              isRunning ? 'text-emerald-700' : isPaused ? 'text-amber-700' : 'text-[#5A7168]'
            }`}
          >
            {status}
          </span>
        </div>
      </div>

      {actionError && (
        <div className="p-2.5 bg-rose-50 border border-rose-200 rounded-xl text-xs text-rose-700">
          {actionError}
        </div>
      )}

      {!isAdmin && (
        <div className="p-2.5 bg-[#F8FBFA] border border-[#E2ECE7] rounded-xl text-xs text-[#5A7168] flex items-center gap-2">
          <Lock className="w-3.5 h-3.5 text-amber-600" />
          <span>Risk Admin role required to start or stop the transaction simulator.</span>
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-[#EEF4F1]">
        <div className="flex items-center gap-2">
          {!isRunning ? (
            <button
              onClick={() => handleAction(() => startDemo(3.5))}
              disabled={loadingAction || !isAdmin}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#0D5C43] hover:bg-[#0A4A36] text-white text-xs font-semibold transition disabled:opacity-40 cursor-pointer"
            >
              <Play className="w-3.5 h-3.5 fill-current" />
              <span>{isPaused ? 'Resume Simulator' : 'Start Simulator'}</span>
            </button>
          ) : (
            <button
              onClick={() => handleAction(pauseDemo)}
              disabled={loadingAction || !isAdmin}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-amber-600 hover:bg-amber-500 text-white text-xs font-semibold transition disabled:opacity-40 cursor-pointer"
            >
              <Pause className="w-3.5 h-3.5 fill-current" />
              <span>Pause</span>
            </button>
          )}

          <button
            onClick={() => handleAction(stopDemo)}
            disabled={loadingAction || status === 'STOPPED' || !isAdmin}
            className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#F4F8F6] hover:bg-[#E7F1EC] border border-[#E2ECE7] text-[#0F2922] text-xs font-semibold transition disabled:opacity-40 cursor-pointer"
          >
            <Square className="w-3.5 h-3.5 fill-current" />
            <span>Stop</span>
          </button>
        </div>

        <div className="flex items-center gap-4 text-xs font-mono text-[#5A7168]">
          <span>
            Generated: <strong className="text-[#0F2922]">{demoStatus?.events_generated || 0}</strong>
          </span>
          <span>
            Rate: <strong className="text-[#0F2922]">{demoStatus?.interval_seconds || 4}s</strong>
          </span>
        </div>
      </div>
    </div>
  );
}
