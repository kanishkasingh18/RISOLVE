import React, { useState, useEffect } from 'react';
import { fetchRiskOpsAnalytics } from '../api/api';
import { 
  BarChart3, 
  AlertTriangle, 
  RefreshCw, 
  Loader2,
  Scale,
  UserCheck
} from 'lucide-react';

import { useRealtime } from '../realtime/RealtimeContext';

export default function RiskOpsConsole() {
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const { lastEvent } = useRealtime();

  const loadAnalytics = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchRiskOpsAnalytics();
      setAnalytics(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAnalytics();
  }, []);

  useEffect(() => {
    if (!lastEvent) return;
    const opsEventTypes = [
      'HUMAN_DECISION_RECORDED',
      'AI_RECOMMENDATION_OVERRIDDEN',
      'FINAL_OUTCOME_RECORDED',
      'FEEDBACK_SUBMITTED',
    ];
    if (opsEventTypes.includes(lastEvent.event_type)) {
      fetchRiskOpsAnalytics().then(setAnalytics).catch(() => {});
    }
  }, [lastEvent]);


  if (loading) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center p-12 bg-slate-950 text-slate-400">
        <Loader2 className="w-8 h-8 text-indigo-500 animate-spin mb-3" />
        <span className="text-xs font-mono">Loading Risk Operations Console analytics...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex-1 p-8 text-center text-rose-400 flex flex-col items-center justify-center bg-slate-950">
        <AlertTriangle className="w-12 h-12 mb-4 text-rose-500 opacity-60" />
        <p className="font-bold text-base text-white">Failed to load Risk Operations Console</p>
        <p className="text-xs mt-1 text-slate-400">{error}</p>
        <button onClick={loadAnalytics} className="mt-4 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-xs font-bold transition-all cursor-pointer">
          Retry Analytics
        </button>
      </div>
    );
  }

  if (!analytics) return null;

  const formatSecs = (secs) => {
    if (secs === null || secs === undefined) return 'N/A';
    const m = Math.floor(secs / 60);
    const s = Math.round(secs % 60);
    return m > 0 ? `${m}m ${s}s` : `${s}s`;
  };

  return (
    <div className="flex-1 overflow-y-auto bg-slate-950 p-6 space-y-6 max-w-7xl mx-auto w-full">
      {/* Console Title Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-slate-900/80 border border-slate-800 p-5 rounded-2xl backdrop-blur-md">
        <div className="flex items-center gap-3.5">
          <div className="w-10 h-10 rounded-xl bg-indigo-600 text-white flex items-center justify-center font-bold shadow-lg shadow-indigo-600/30 shrink-0">
            <BarChart3 className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-lg font-black text-white tracking-tight font-mono">RISK OPERATIONS CONSOLE</h1>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                Executive &amp; Reviewer View
              </span>
            </div>
            <p className="text-xs text-slate-400 font-medium mt-0.5">
              Human-in-the-Loop Performance, Override Analytics &amp; Outcome Intelligence
            </p>
          </div>
        </div>

        <button 
          onClick={loadAnalytics}
          className="flex items-center gap-2 px-4 py-2 bg-slate-800 hover:bg-slate-700 text-white text-xs font-bold rounded-xl transition-all border border-slate-700 w-fit cursor-pointer"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Refresh Operations Data
        </button>
      </div>

      {/* Top 6 KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-6 gap-3.5">
        <div className="bg-slate-900/90 border border-slate-800 p-4 rounded-2xl">
          <p className="text-[10px] font-bold text-slate-400 uppercase tracking-wider font-mono">Total Cases</p>
          <p className="text-2xl font-black text-white font-mono mt-1.5">{analytics.total_cases}</p>
          <p className="text-[10px] text-slate-500 mt-1">Evaluated cases</p>
        </div>

        <div className="bg-slate-900/90 border border-amber-500/30 p-4 rounded-2xl">
          <p className="text-[10px] font-bold text-amber-400 uppercase tracking-wider font-mono">Pending Review</p>
          <p className="text-2xl font-black text-amber-300 font-mono mt-1.5">{analytics.pending_reviews}</p>
          <p className="text-[10px] text-amber-400/80 mt-1">Awaiting decision</p>
        </div>

        <div className="bg-slate-900/90 border border-emerald-500/30 p-4 rounded-2xl">
          <p className="text-[10px] font-bold text-emerald-400 uppercase tracking-wider font-mono">Reviewed Cases</p>
          <p className="text-2xl font-black text-emerald-300 font-mono mt-1.5">{analytics.reviewed_cases}</p>
          <p className="text-[10px] text-emerald-400/80 mt-1">Decisions recorded</p>
        </div>

        <div className="bg-slate-900/90 border border-indigo-500/30 p-4 rounded-2xl">
          <p className="text-[10px] font-bold text-indigo-400 uppercase tracking-wider font-mono">AI-Human Agree</p>
          <p className="text-2xl font-black text-indigo-300 font-mono mt-1.5">
            {analytics.ai_human_agreement_rate != null ? `${analytics.ai_human_agreement_rate.toFixed(0)}%` : 'N/A'}
          </p>
          <p className="text-[10px] text-indigo-400/80 mt-1">Recommendation alignment</p>
        </div>

        <div className="bg-slate-900/90 border border-rose-500/30 p-4 rounded-2xl">
          <p className="text-[10px] font-bold text-rose-400 uppercase tracking-wider font-mono">Override Rate</p>
          <p className="text-2xl font-black text-rose-300 font-mono mt-1.5">
            {analytics.ai_override_rate != null ? `${analytics.ai_override_rate.toFixed(0)}%` : 'N/A'}
          </p>
          <p className="text-[10px] text-rose-400/80 mt-1">Human decision override</p>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 p-4 rounded-2xl">
          <p className="text-[10px] font-bold text-slate-400 uppercase tracking-wider font-mono">Avg Review Time</p>
          <p className="text-2xl font-black text-white font-mono mt-1.5">{formatSecs(analytics.average_review_time_seconds)}</p>
          <p className="text-[10px] text-slate-500 mt-1">Per case turnaround</p>
        </div>
      </div>

      {/* Main Analytics Cards Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        
        {/* Human Decisions Distribution */}
        <div className="bg-slate-900/90 border border-slate-800 p-5 rounded-2xl space-y-4">
          <div className="flex items-center justify-between border-b border-slate-800 pb-3">
            <div className="flex items-center gap-2">
              <UserCheck className="w-4 h-4 text-emerald-400" />
              <h3 className="text-xs font-extrabold text-white uppercase tracking-wider font-mono">
                HUMAN DECISION DISTRIBUTION
              </h3>
            </div>
            <span className="text-[10px] text-slate-500 font-mono">Operational Action</span>
          </div>

          <div className="space-y-3">
            {Object.entries(analytics.outcome_distribution || {}).length === 0 ? (
              <p className="text-xs text-slate-500 py-4 text-center font-mono">No decisions recorded yet.</p>
            ) : (
              Object.entries(analytics.outcome_distribution || {}).map(([dec, count]) => {
                const total = Object.values(analytics.outcome_distribution || {}).reduce((a,b) => a+b, 0) || 1;
                const pct = Math.round((count / total) * 100);
                return (
                  <div key={dec} className="space-y-1">
                    <div className="flex justify-between text-xs font-mono">
                      <span className="text-slate-300 font-bold">{dec.replace(/_/g, ' ')}</span>
                      <span className="text-slate-400">{count} ({pct}%)</span>
                    </div>
                    <div className="w-full h-2 bg-slate-950 rounded-full overflow-hidden border border-slate-800">
                      <div 
                        className={`h-full rounded-full transition-all duration-500 ${
                          dec === 'VERIFIED_LEGITIMATE' ? 'bg-emerald-500' : dec === 'CONFIRMED_RISK' ? 'bg-rose-500' : 'bg-indigo-500'
                        }`} 
                        style={{ width: `${pct}%` }} 
                      />
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Override Reason Breakdown */}
        <div className="bg-slate-900/90 border border-slate-800 p-5 rounded-2xl space-y-4">
          <div className="flex items-center justify-between border-b border-slate-800 pb-3">
            <div className="flex items-center gap-2">
              <Scale className="w-4 h-4 text-amber-400" />
              <h3 className="text-xs font-extrabold text-white uppercase tracking-wider font-mono">
                OVERRIDE REASON BREAKDOWN
              </h3>
            </div>
            <span className="text-[10px] text-amber-400 font-mono">Discrepancy Analysis</span>
          </div>

          <div className="space-y-3">
            {Object.entries(analytics.override_reasons || {}).length === 0 ? (
              <p className="text-xs text-slate-500 py-4 text-center font-mono">No human overrides recorded yet.</p>
            ) : (
              Object.entries(analytics.override_reasons || {}).map(([reason, count]) => (
                <div key={reason} className="p-3 bg-slate-950 border border-amber-500/20 rounded-xl flex items-center justify-between">
                  <span className="text-xs font-mono font-bold text-amber-300">{reason.replace(/_/g, ' ')}</span>
                  <span className="px-2.5 py-0.5 bg-amber-500/20 text-amber-300 font-mono text-xs font-bold rounded-lg">
                    {count} case{count > 1 ? 's' : ''}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
