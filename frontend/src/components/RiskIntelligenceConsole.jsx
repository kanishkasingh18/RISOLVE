import React, { useState, useEffect, useCallback } from 'react';
import {
  fetchRiskIntelligenceOverview,
  fetchRiskIntelligenceTrends,
  fetchRiskIntelligenceSignals,
  fetchMerchantRiskIntelligence,
  fetchCustomerPatternAnalytics,
  fetchAIvsHumanIntelligence,
  fetchEmergingRiskPatterns
} from '../api/api';
import { 
  TrendingUp, 
  ShieldAlert, 
  AlertTriangle, 
  Loader2, 
  Store, 
  Flame,
  ShieldCheck
} from 'lucide-react';

import { useRealtime } from '../realtime/RealtimeContext';

export default function RiskIntelligenceConsole() {
  const [periodDays, setPeriodDays] = useState(30);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const { lastEvent } = useRealtime();

  const [overview, setOverview] = useState(null);
  const [signals, setSignals] = useState(null);
  const [merchants, setMerchants] = useState(null);
  const [emerging, setEmerging] = useState(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [ov, , sig, mer, , , em] = await Promise.all([
        fetchRiskIntelligenceOverview(periodDays),
        fetchRiskIntelligenceTrends(periodDays || 30),
        fetchRiskIntelligenceSignals(periodDays),
        fetchMerchantRiskIntelligence(periodDays),
        fetchCustomerPatternAnalytics(periodDays),
        fetchAIvsHumanIntelligence(periodDays),
        fetchEmergingRiskPatterns(periodDays || 30)
      ]);
      setOverview(ov);
      setSignals(sig);
      setMerchants(mer);
      setEmerging(em);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [periodDays]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  useEffect(() => {
    if (!lastEvent) return;
    const intelTypes = ['RISK_PATTERN_DETECTED', 'TRANSACTION_RECEIVED', 'HUMAN_DECISION_RECORDED'];
    if (intelTypes.includes(lastEvent.event_type)) {
      fetchRiskIntelligenceOverview(periodDays).then(setOverview).catch(() => {});
      fetchEmergingRiskPatterns(periodDays || 30).then(setEmerging).catch(() => {});
    }
  }, [lastEvent, periodDays]);


  if (loading) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center p-12 bg-slate-950 text-slate-400">
        <Loader2 className="w-8 h-8 text-indigo-500 animate-spin mb-3" />
        <span className="text-xs font-mono">Synthesizing portfolio risk intelligence &amp; emerging patterns...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex-1 p-8 text-center text-rose-400 flex flex-col items-center justify-center bg-slate-950">
        <AlertTriangle className="w-12 h-12 mb-4 text-rose-500 opacity-60" />
        <p className="font-bold text-base text-white">Failed to load Risk Intelligence Console</p>
        <p className="text-xs mt-1 text-slate-400">{error}</p>
        <button onClick={loadData} className="mt-4 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-xs font-bold transition-all cursor-pointer">
          Retry Intelligence Load
        </button>
      </div>
    );
  }

  // Conflict rate derived from signals
  const conflictPct = signals?.conflicting_cases_pct ?? 0;

  return (
    <div className="flex-1 overflow-y-auto bg-slate-950 p-6 space-y-6 max-w-7xl mx-auto w-full font-sans">
      {/* Console Header Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-slate-900/80 border border-slate-800 p-5 rounded-2xl backdrop-blur-md">
        <div className="flex items-center gap-3.5">
          <div className="w-10 h-10 rounded-xl bg-indigo-600 text-white flex items-center justify-center font-bold shadow-lg shadow-indigo-600/30 shrink-0">
            <TrendingUp className="w-5 h-5 text-indigo-100" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-lg font-black text-white tracking-tight font-mono">PORTFOLIO RISK INTELLIGENCE</h1>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                Pattern Analytics Layer
              </span>
            </div>
            <p className="text-xs text-slate-400 font-medium mt-0.5">
              Macro Risk Trends, Signal Distribution &amp; Emerging Threat Detection
            </p>
          </div>
        </div>

        {/* Time Period Filter Pills */}
        <div className="flex items-center bg-slate-950 p-1 rounded-xl border border-slate-800 shrink-0">
          {[
            { label: '7 Days', val: 7 },
            { label: '30 Days', val: 30 },
            { label: '90 Days', val: 90 },
            { label: 'All Time', val: null },
          ].map((item) => (
            <button
              key={String(item.val)}
              onClick={() => setPeriodDays(item.val)}
              className={`px-3 py-1.5 rounded-lg text-xs font-mono font-bold transition-all cursor-pointer ${
                periodDays === item.val
                  ? 'bg-indigo-600 text-white shadow-md'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              {item.label}
            </button>
          ))}
        </div>
      </div>

      {/* Top Macro Overview KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-slate-900/90 border border-slate-800 p-4 rounded-2xl">
          <span className="text-[10px] font-mono font-bold text-slate-400 uppercase tracking-wider block">
            TOTAL EVALUATED VOLUME
          </span>
          <p className="text-2xl font-black text-white font-mono mt-1.5">
            {overview?.total_transactions?.toLocaleString() ?? '0'}
          </p>
          <span className="text-[10px] text-slate-500 mt-1 block">Portfolio transactions</span>
        </div>

        <div className="bg-slate-900/90 border border-rose-500/30 p-4 rounded-2xl">
          <span className="text-[10px] font-mono font-bold text-rose-400 uppercase tracking-wider block">
            ELEVATED RISK RATE
          </span>
          <p className="text-2xl font-black text-rose-300 font-mono mt-1.5">
            {overview?.risk_rate_pct != null ? `${overview.risk_rate_pct.toFixed(1)}%` : '0%'}
          </p>
          <span className="text-[10px] text-rose-400/80 mt-1 block">Flagged by ML engine</span>
        </div>

        <div className="bg-slate-900/90 border border-amber-500/30 p-4 rounded-2xl">
          <span className="text-[10px] font-mono font-bold text-amber-400 uppercase tracking-wider block">
            EVIDENCE CONFLICT RATE
          </span>
          <p className="text-2xl font-black text-amber-300 font-mono mt-1.5">
            {conflictPct.toFixed(1)}%
          </p>
          <span className="text-[10px] text-amber-400/80 mt-1 block">Trust vs ML score clashes</span>
        </div>

        <div className="bg-slate-900/90 border border-indigo-500/30 p-4 rounded-2xl">
          <span className="text-[10px] font-mono font-bold text-indigo-400 uppercase tracking-wider block">
            EMERGING THREAT PATTERNS
          </span>
          <p className="text-2xl font-black text-indigo-300 font-mono mt-1.5">
            {emerging?.alerts?.length ?? 0}
          </p>
          <span className="text-[10px] text-indigo-400/80 mt-1 block">Active signal spikes</span>
        </div>
      </div>

      {/* Emerging Risk Pattern Alert Section */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 space-y-4">
        <div className="flex items-center justify-between border-b border-slate-800 pb-3">
          <div className="flex items-center gap-2">
            <Flame className="w-4 h-4 text-amber-400 animate-pulse" />
            <h3 className="text-xs font-extrabold text-white uppercase tracking-wider font-mono">
              EMERGING THREAT PATTERNS &amp; SIGNAL ANOMALIES
            </h3>
          </div>
          <span className="text-[10px] px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 font-mono font-bold">
            Real-Time Anomaly Engine
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {!emerging?.alerts?.length ? (
            <div className="col-span-full p-8 text-center text-xs text-slate-500 font-mono bg-slate-950 rounded-xl border border-slate-800">
              No elevated emerging pattern anomalies detected in the selected time window.
            </div>
          ) : (
            emerging.alerts.map((pat, idx) => (
              <div key={idx} className="p-4 bg-slate-950 border border-amber-500/20 rounded-xl space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-bold text-amber-300 truncate max-w-[70%]">{pat.signal_name}</span>
                  <span className={`text-[9px] px-2 py-0.5 rounded font-mono font-bold uppercase ${
                    pat.severity === 'CRITICAL' || pat.severity === 'HIGH'
                      ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30'
                      : 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                  }`}>
                    {pat.severity}
                  </span>
                </div>
                <p className="text-xs text-slate-300 leading-relaxed">{pat.description}</p>
                <div className="pt-2 border-t border-slate-900 flex justify-between items-center text-[10px] font-mono text-slate-400">
                  <span>Change: <strong className={pat.pct_change > 0 ? 'text-rose-400' : 'text-emerald-400'}>
                    {pat.pct_change > 0 ? '+' : ''}{pat.pct_change.toFixed(0)}%
                  </strong></span>
                  <span>Now: {pat.current_period_count} vs prev: {pat.previous_period_count}</span>
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Grid: Top Risk Reason Codes & Top Merchant Risk Patterns */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        
        {/* Risk Signal Reason Codes */}
        <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 space-y-4">
          <div className="flex items-center justify-between border-b border-slate-800 pb-3">
            <div className="flex items-center gap-2">
              <ShieldAlert className="w-4 h-4 text-rose-400" />
              <h3 className="text-xs font-extrabold text-white uppercase tracking-wider font-mono">
                TOP RISK SIGNAL FREQUENCY
              </h3>
            </div>
            <span className="text-[10px] text-slate-500 font-mono">Reason Code Telemetry</span>
          </div>

          <div className="space-y-3">
            {!signals?.risk_signals?.length ? (
              <p className="text-xs text-slate-500 font-mono text-center py-4">No risk signals data available.</p>
            ) : (
              signals.risk_signals.map((sig, idx) => (
                <div key={idx} className="p-3 bg-slate-950 border border-slate-800 rounded-xl flex items-center justify-between font-mono text-xs">
                  <span className="text-slate-200 font-bold capitalize">{sig.signal_name?.replace(/_/g, ' ')}</span>
                  <div className="flex items-center gap-3">
                    <span className="text-slate-400">{sig.count} occurrences</span>
                    <span className="px-2 py-0.5 bg-rose-500/20 text-rose-300 rounded text-[10px] font-bold">
                      {sig.percentage_of_flagged?.toFixed(0)}%
                    </span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Trust Signal Section */}
        <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 space-y-4">
          <div className="flex items-center justify-between border-b border-slate-800 pb-3">
            <div className="flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-emerald-400" />
              <h3 className="text-xs font-extrabold text-white uppercase tracking-wider font-mono">
                TRUST SIGNAL DISTRIBUTION
              </h3>
            </div>
            <span className="text-[10px] text-slate-500 font-mono">Trust Pattern Telemetry</span>
          </div>

          <div className="space-y-3">
            {!signals?.trust_signals?.length ? (
              <p className="text-xs text-slate-500 font-mono text-center py-4">No trust signals data available.</p>
            ) : (
              signals.trust_signals.map((sig, idx) => (
                <div key={idx} className="p-3 bg-slate-950 border border-slate-800 rounded-xl flex items-center justify-between font-mono text-xs">
                  <span className="text-slate-200 font-bold capitalize">{sig.signal_name?.replace(/_/g, ' ')}</span>
                  <div className="flex items-center gap-3">
                    <span className="text-slate-400">{sig.count} occurrences</span>
                    <span className="px-2 py-0.5 bg-emerald-500/20 text-emerald-300 rounded text-[10px] font-bold">
                      {sig.percentage_of_flagged?.toFixed(0)}%
                    </span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Merchant Risk Clusters */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 space-y-4">
        <div className="flex items-center justify-between border-b border-slate-800 pb-3">
          <div className="flex items-center gap-2">
            <Store className="w-4 h-4 text-indigo-400" />
            <h3 className="text-xs font-extrabold text-white uppercase tracking-wider font-mono">
              MERCHANT PATTERN RISK CLUSTERS
            </h3>
          </div>
          <span className="text-[10px] text-slate-500 font-mono">High Risk Outlets</span>
        </div>

        <div className="space-y-3">
          {!merchants?.merchants?.length ? (
            <p className="text-xs text-slate-500 font-mono text-center py-4">No merchant data available.</p>
          ) : (
            merchants.merchants.slice(0, 6).map((mer, idx) => (
              <div key={idx} className="p-3 bg-slate-950 border border-slate-800 rounded-xl flex items-center justify-between font-mono text-xs">
                <div>
                  <span className="text-slate-200 font-bold block">{mer.business_name || mer.merchant_id}</span>
                  <span className="text-[10px] text-slate-500">{mer.merchant_id}</span>
                </div>
                <div className="text-right">
                  <span className="text-rose-400 font-bold block">{mer.risk_rate_pct?.toFixed(1) ?? 0}% Risk Rate</span>
                  <span className="text-[10px] text-slate-400">{mer.transaction_count} transactions</span>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
