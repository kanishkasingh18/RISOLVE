import React, { useState } from 'react';
import { useRealtime } from '../realtime/RealtimeContext';
import { UserRole, hasRole } from '../api/auth';
import { Play, Pause, Square, Zap, Lock } from 'lucide-react';

export default function DemoSimulationControl({ currentUser }) {
  const { demoStatus, startDemo, pauseDemo, stopDemo } = useRealtime();
  const [loadingAction, setLoadingAction] = useState(false);

  const isAdmin = hasRole(currentUser?.role, UserRole.RISK_ADMIN);
  const status = demoStatus?.status || 'STOPPED';
  const isRunning = status === 'RUNNING';
  const isPaused = status === 'PAUSED';

  const handleAction = async (actionFn) => {
    if (!isAdmin) return;
    setLoadingAction(true);
    try {
      await actionFn();
    } catch (err) {
      console.error('[DemoControl] Error toggling simulation action:', err);
    } finally {
      setLoadingAction(false);
    }
  };

  return (
    <div className="bg-slate-900/90 border border-slate-800/80 rounded-2xl p-4 shadow-xl backdrop-blur-md space-y-3">
      {/* Header with Safety Label */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="p-2 bg-amber-500/10 border border-amber-500/20 rounded-xl text-amber-400">
            <Zap className="w-4 h-4" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-xs font-black font-mono tracking-tight text-white uppercase">
                Demo Transaction Stream
              </h3>
              <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-amber-500/10 text-amber-400 border border-amber-500/20">
                DEMO / SIMULATION MODE
              </span>
            </div>
            <p className="text-[11px] text-slate-400 font-sans">
              Development-only synthetic transaction event generator
            </p>
          </div>
        </div>

        {/* Status Indicator */}
        <div className="flex items-center gap-2 font-mono text-xs">
          <span
            className={`w-2.5 h-2.5 rounded-full ${
              isRunning ? 'bg-emerald-400 animate-ping' : isPaused ? 'bg-amber-400' : 'bg-slate-600'
            }`}
          />
          <span
            className={`font-bold text-[11px] uppercase ${
              isRunning ? 'text-emerald-400' : isPaused ? 'text-amber-400' : 'text-slate-400'
            }`}
          >
            {status}
          </span>
        </div>
      </div>

      {!isAdmin && (
        <div className="p-2 bg-slate-950 border border-slate-800 rounded-xl text-[11px] font-mono text-slate-400 flex items-center gap-2">
          <Lock className="w-3.5 h-3.5 text-amber-400" />
          <span>RISK ADMIN REQUIRED: Only Risk Administrators can operate the live demo simulator.</span>
        </div>
      )}

      {/* Control Buttons */}
      <div className="flex items-center justify-between gap-3 pt-2 border-t border-slate-800/80">
        <div className="flex items-center gap-2">
          {!isRunning ? (
            <button
              onClick={() => handleAction(() => startDemo(3.5))}
              disabled={loadingAction || !isAdmin}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-mono font-bold transition shadow-lg shadow-emerald-600/20 disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
            >
              <Play className="w-3.5 h-3.5 fill-current" />
              <span>{isPaused ? 'RESUME DEMO' : 'START DEMO'}</span>
            </button>
          ) : (
            <button
              onClick={() => handleAction(pauseDemo)}
              disabled={loadingAction || !isAdmin}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-amber-600 hover:bg-amber-500 text-white text-xs font-mono font-bold transition shadow-lg shadow-amber-600/20 disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
            >
              <Pause className="w-3.5 h-3.5 fill-current" />
              <span>PAUSE DEMO</span>
            </button>
          )}

          <button
            onClick={() => handleAction(stopDemo)}
            disabled={loadingAction || status === 'STOPPED' || !isAdmin}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-mono font-bold transition disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
          >
            <Square className="w-3.5 h-3.5 fill-current" />
            <span>STOP</span>
          </button>
        </div>

        {/* Telemetry Metrics */}
        <div className="flex items-center gap-4 text-[11px] font-mono text-slate-400">
          <div>
            <span>Generated: </span>
            <span className="font-bold text-slate-200">{demoStatus?.events_generated || 0}</span>
          </div>
          <div>
            <span>Rate: </span>
            <span className="font-bold text-slate-200">{demoStatus?.interval_seconds || 4}s</span>
          </div>
        </div>
      </div>
    </div>
  );
}
