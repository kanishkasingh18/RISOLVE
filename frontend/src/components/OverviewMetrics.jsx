import React from 'react';
import { Activity, AlertTriangle, Scale } from 'lucide-react';

export default function OverviewMetrics({ transactions = [] }) {
  const totalAnalyzed = transactions && transactions.length > 0 ? 20000 + transactions.length : 20000; 
  const totalFlagged = 2650;
  const conflictsDetected = 412;

  return (
    <div className="grid grid-cols-3 gap-2.5">
      <div className="bg-slate-900/90 border border-slate-800 p-3 rounded-xl flex items-center gap-2.5">
        <div className="p-2 bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 rounded-lg shrink-0">
          <Activity className="w-4 h-4" />
        </div>
        <div className="min-w-0">
          <p className="text-[10px] text-slate-400 font-semibold uppercase tracking-wider truncate">Transactions</p>
          <p className="text-base font-extrabold text-white font-mono">{totalAnalyzed.toLocaleString()}</p>
        </div>
      </div>

      <div className="bg-slate-900/90 border border-slate-800 p-3 rounded-xl flex items-center gap-2.5">
        <div className="p-2 bg-rose-500/10 text-rose-400 border border-rose-500/20 rounded-lg shrink-0">
          <AlertTriangle className="w-4 h-4" />
        </div>
        <div className="min-w-0">
          <p className="text-[10px] text-slate-400 font-semibold uppercase tracking-wider truncate">Elevated Risk</p>
          <p className="text-base font-extrabold text-white font-mono">{totalFlagged.toLocaleString()}</p>
        </div>
      </div>

      <div className="bg-slate-900/90 border border-slate-800 p-3 rounded-xl flex items-center gap-2.5">
        <div className="p-2 bg-amber-500/10 text-amber-400 border border-amber-500/20 rounded-lg shrink-0">
          <Scale className="w-4 h-4" />
        </div>
        <div className="min-w-0">
          <p className="text-[10px] text-slate-400 font-semibold uppercase tracking-wider truncate">Trust Conflicts</p>
          <p className="text-base font-extrabold text-white font-mono">{conflictsDetected.toLocaleString()}</p>
        </div>
      </div>
    </div>
  );
}
