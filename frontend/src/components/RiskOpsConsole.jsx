import React, { useState, useEffect } from 'react';
import { fetchRiskOpsAnalytics } from '../api/api';
import { AlertTriangle, RefreshCw, Loader2, Scale, UserCheck } from 'lucide-react';
import { useRealtime } from '../realtime/useRealtime';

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
      <div className="bg-white border border-[#E2ECE7] rounded-2xl p-12 flex flex-col items-center justify-center text-[#5A7168]">
        <Loader2 className="w-7 h-7 text-[#0D5C43] animate-spin mb-2" />
        <span className="text-xs font-medium">Loading Risk Operations analytics...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-white border border-rose-200 rounded-2xl p-8 text-center space-y-2">
        <AlertTriangle className="w-8 h-8 text-rose-500 mx-auto" />
        <p className="text-sm font-bold text-[#0F2922]">Failed to load Risk Operations Console</p>
        <p className="text-xs text-[#5A7168]">{error}</p>
        <button
          onClick={loadAnalytics}
          className="mt-2 px-4 py-2 bg-[#0D5C43] text-white rounded-xl text-xs font-semibold cursor-pointer"
        >
          Retry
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
    <div className="space-y-5">
      <div className="flex justify-end">
        <button
          onClick={loadAnalytics}
          className="inline-flex items-center gap-2 px-3.5 py-2 bg-white border border-[#E2ECE7] hover:bg-[#F4F8F6] text-xs font-semibold text-[#0F2922] rounded-xl cursor-pointer"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          <span>Refresh Operations Data</span>
        </button>
      </div>

      {/* 6 KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-6 gap-3.5">
        {[
          { label: 'Total Cases', val: analytics.total_cases, sub: 'Evaluated cases', cls: 'text-[#0F2922]' },
          { label: 'Pending Review', val: analytics.pending_reviews, sub: 'Awaiting decision', cls: 'text-amber-600' },
          { label: 'Reviewed', val: analytics.reviewed_cases, sub: 'Decisions recorded', cls: 'text-emerald-600' },
          {
            label: 'AI-Human Agree',
            val: analytics.ai_human_agreement_rate != null ? `${analytics.ai_human_agreement_rate.toFixed(0)}%` : 'N/A',
            sub: 'Alignment rate',
            cls: 'text-[#0D5C43]',
          },
          {
            label: 'Override Rate',
            val: analytics.ai_override_rate != null ? `${analytics.ai_override_rate.toFixed(0)}%` : 'N/A',
            sub: 'Human overrides',
            cls: 'text-rose-600',
          },
          {
            label: 'Avg Review Time',
            val: formatSecs(analytics.average_review_time_seconds),
            sub: 'Per case turnaround',
            cls: 'text-[#0F2922]',
          },
        ].map((kpi) => (
          <div key={kpi.label} className="bg-white border border-[#E2ECE7] rounded-2xl p-4 shadow-sm">
            <p className="text-[10px] font-bold text-[#5A7168] uppercase tracking-wider">{kpi.label}</p>
            <p className={`text-2xl font-extrabold font-mono mt-1 ${kpi.cls}`}>{kpi.val}</p>
            <p className="text-[11px] text-[#5A7168] mt-0.5">{kpi.sub}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Outcome Distribution */}
        <div className="bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm space-y-4">
          <h3 className="text-sm font-bold text-[#0F2922] flex items-center gap-2 border-b border-[#EEF4F1] pb-3">
            <UserCheck className="w-4 h-4 text-[#0D5C43]" /> Outcome Distribution
          </h3>
          {Object.entries(analytics.outcome_distribution || {}).length === 0 ? (
            <p className="text-xs text-[#5A7168] text-center py-4">No outcomes recorded yet.</p>
          ) : (
            <div className="space-y-3">
              {Object.entries(analytics.outcome_distribution || {}).map(([dec, count]) => {
                const total = Object.values(analytics.outcome_distribution || {}).reduce((a, b) => a + b, 0) || 1;
                const pct = Math.round((count / total) * 100);
                return (
                  <div key={dec} className="space-y-1">
                    <div className="flex justify-between text-xs font-mono">
                      <span className="text-[#0F2922] font-semibold">{dec.replace(/_/g, ' ')}</span>
                      <span className="text-[#5A7168]">
                        {count} ({pct}%)
                      </span>
                    </div>
                    <div className="w-full h-2 bg-[#EDF4F0] rounded-full overflow-hidden">
                      <div
                        className={`h-full rounded-full ${
                          dec === 'VERIFIED_LEGITIMATE'
                            ? 'bg-emerald-500'
                            : dec === 'CONFIRMED_RISK'
                            ? 'bg-rose-500'
                            : 'bg-[#0D5C43]'
                        }`}
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Override Reason Breakdown */}
        <div className="bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm space-y-4">
          <h3 className="text-sm font-bold text-[#0F2922] flex items-center gap-2 border-b border-[#EEF4F1] pb-3">
            <Scale className="w-4 h-4 text-amber-600" /> Override Reason Breakdown
          </h3>
          {Object.entries(analytics.override_reasons || {}).length === 0 ? (
            <p className="text-xs text-[#5A7168] text-center py-4">No human overrides recorded yet.</p>
          ) : (
            <div className="space-y-2.5">
              {Object.entries(analytics.override_reasons || {}).map(([reason, count]) => (
                <div
                  key={reason}
                  className="p-3 bg-[#F8FBFA] border border-[#E2ECE7] rounded-xl flex items-center justify-between text-xs"
                >
                  <span className="font-mono font-semibold text-[#0F2922]">{reason.replace(/_/g, ' ')}</span>
                  <span className="px-2.5 py-0.5 rounded-full bg-amber-50 text-amber-700 border border-amber-200 font-mono font-bold">
                    {count} case{count > 1 ? 's' : ''}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
