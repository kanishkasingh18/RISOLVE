import React, { useState, useEffect, useCallback } from 'react';
import {
  fetchRiskIntelligenceOverview,
  fetchRiskIntelligenceSignals,
  fetchMerchantRiskIntelligence,
  fetchEmergingRiskPatterns,
} from '../api/api';
import {
  TrendingUp,
  ShieldAlert,
  AlertTriangle,
  Loader2,
  Store,
  Flame,
  ShieldCheck,
  BarChart3,
} from 'lucide-react';
import { useRealtime } from '../realtime/useRealtime';
import RiskOpsConsole from './RiskOpsConsole';

export default function RiskIntelligenceConsole() {
  const [subTab, setSubTab] = useState('portfolio'); // 'portfolio' | 'operations'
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
      const [ov, sig, mer, em] = await Promise.all([
        fetchRiskIntelligenceOverview(periodDays),
        fetchRiskIntelligenceSignals(periodDays),
        fetchMerchantRiskIntelligence(periodDays),
        fetchEmergingRiskPatterns(periodDays || 30),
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
      fetchRiskIntelligenceOverview(periodDays).then(setOverview).catch(() => { });
      fetchEmergingRiskPatterns(periodDays || 30).then(setEmerging).catch(() => { });
    }
  }, [lastEvent, periodDays]);

  const conflictPct = signals?.conflicting_cases_pct ?? 0;

  return (
    <div className="space-y-6">
      {/* Header + Sub-Tab Switcher */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#0F2922] tracking-tight">Risk Intelligence</h1>
          <p className="text-sm text-[#5A7168] mt-0.5">
            Explore portfolio risk patterns, emerging threats, and reviewer operations metrics.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="inline-flex bg-white border border-[#E2ECE7] p-1 rounded-xl shadow-sm">
            <button
              onClick={() => setSubTab('portfolio')}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer ${subTab === 'portfolio' ? 'bg-[#0D5C43] text-white' : 'text-[#5A7168] hover:text-[#0F2922]'
                }`}
            >
              <TrendingUp className="w-3.5 h-3.5" />
              <span>Portfolio Patterns</span>
            </button>
            <button
              onClick={() => setSubTab('operations')}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer ${subTab === 'operations' ? 'bg-[#0D5C43] text-white' : 'text-[#5A7168] hover:text-[#0F2922]'
                }`}
            >
              <BarChart3 className="w-3.5 h-3.5" />
              <span>Risk Operations</span>
            </button>
          </div>

          {subTab === 'portfolio' && (
            <div className="inline-flex bg-white border border-[#E2ECE7] p-1 rounded-xl shadow-sm">
              {[
                { label: '7D', val: 7 },
                { label: '30D', val: 30 },
                { label: '90D', val: 90 },
                { label: 'All', val: null },
              ].map((item) => (
                <button
                  key={String(item.val)}
                  onClick={() => setPeriodDays(item.val)}
                  className={`px-2.5 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer ${periodDays === item.val
                      ? 'bg-[#0D5C43] text-white'
                      : 'text-[#5A7168] hover:text-[#0F2922]'
                    }`}
                >
                  {item.label}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      {subTab === 'operations' ? (
        <RiskOpsConsole />
      ) : loading ? (
        <div className="bg-white border border-[#E2ECE7] rounded-2xl p-12 flex flex-col items-center justify-center text-[#5A7168]">
          <Loader2 className="w-7 h-7 animate-spin text-[#0D5C43] mb-2" />
          <span className="text-xs font-medium">Loading portfolio risk intelligence...</span>
        </div>
      ) : error ? (
        <div className="bg-white border border-rose-200 rounded-2xl p-8 text-center space-y-2">
          <AlertTriangle className="w-8 h-8 text-rose-500 mx-auto" />
          <p className="text-sm font-bold text-[#0F2922]">Failed to load Risk Intelligence</p>
          <p className="text-xs text-[#5A7168]">{error}</p>
          <button
            onClick={loadData}
            className="mt-2 px-4 py-2 bg-[#0D5C43] text-white rounded-xl text-xs font-semibold cursor-pointer"
          >
            Retry
          </button>
        </div>
      ) : (
        <>
          {/* KPI Cards */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-white border border-[#E2ECE7] rounded-2xl p-4 shadow-sm">
              <span className="text-[11px] font-semibold text-[#5A7168] uppercase">Evaluated Volume</span>
              <p className="text-2xl font-extrabold text-[#0F2922] font-mono mt-1">
                {overview?.total_transactions?.toLocaleString() ?? '0'}
              </p>
              <span className="text-[11px] text-[#5A7168]">Portfolio transactions</span>
            </div>

            <div className="bg-white border border-[#E2ECE7] rounded-2xl p-4 shadow-sm">
              <span className="text-[11px] font-semibold text-rose-600 uppercase">Elevated Risk Rate</span>
              <p className="text-2xl font-extrabold text-rose-600 font-mono mt-1">
                {overview?.risk_rate_pct != null ? `${overview.risk_rate_pct.toFixed(1)}%` : '0%'}
              </p>
              <span className="text-[11px] text-[#5A7168]">ML-flagged share</span>
            </div>

            <div className="bg-white border border-[#E2ECE7] rounded-2xl p-4 shadow-sm">
              <span className="text-[11px] font-semibold text-amber-700 uppercase">Evidence Conflict Rate</span>
              <p className="text-2xl font-extrabold text-amber-600 font-mono mt-1">{conflictPct.toFixed(1)}%</p>
              <span className="text-[11px] text-[#5A7168]">Risk vs trust clashes</span>
            </div>

            <div className="bg-white border border-[#E2ECE7] rounded-2xl p-4 shadow-sm">
              <span className="text-[11px] font-semibold text-[#0D5C43] uppercase">Emerging Patterns</span>
              <p className="text-2xl font-extrabold text-[#0D5C43] font-mono mt-1">
                {emerging?.alerts?.length ?? 0}
              </p>
              <span className="text-[11px] text-[#5A7168]">Active signal spikes</span>
            </div>
          </div>

          {/* Emerging Threat Patterns */}
          <div className="bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm space-y-4">
            <div className="flex items-center justify-between border-b border-[#EEF4F1] pb-3">
              <h3 className="text-sm font-bold text-[#0F2922] flex items-center gap-2">
                <Flame className="w-4 h-4 text-amber-500" /> Emerging Threat Patterns
              </h3>
              <span className="text-[11px] text-[#5A7168]">Period-over-period comparison</span>
            </div>

            {!emerging?.alerts?.length ? (
              <div className="p-6 text-center text-xs text-[#5A7168] bg-[#F8FBFA] rounded-xl border border-[#E2ECE7]">
                No elevated emerging pattern anomalies detected in this window.
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {emerging.alerts.map((pat, idx) => (
                  <div key={idx} className="p-4 bg-[#F8FBFA] border border-[#E2ECE7] rounded-xl space-y-2">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-xs font-bold text-[#0F2922] truncate">{pat.signal_name}</span>
                      <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-50 text-amber-700 border border-amber-200 font-bold uppercase">
                        {pat.severity}
                      </span>
                    </div>
                    <p className="text-xs text-[#5A7168] leading-relaxed">{pat.description}</p>
                    <div className="pt-2 border-t border-[#E2ECE7] flex justify-between text-[11px] font-mono text-[#5A7168]">
                      <span>
                        Change:{' '}
                        <strong className={pat.pct_change > 0 ? 'text-rose-600' : 'text-emerald-600'}>
                          {pat.pct_change > 0 ? '+' : ''}
                          {pat.pct_change.toFixed(0)}%
                        </strong>
                      </span>
                      <span>
                        {pat.current_period_count} vs {pat.previous_period_count}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Risk vs Trust Signals */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm space-y-3">
              <h3 className="text-sm font-bold text-[#0F2922] flex items-center gap-2 border-b border-[#EEF4F1] pb-3">
                <ShieldAlert className="w-4 h-4 text-rose-500" /> Top Risk Signals
              </h3>
              {!signals?.risk_signals?.length ? (
                <p className="text-xs text-[#5A7168] text-center py-4">No risk signal data available.</p>
              ) : (
                <div className="space-y-2.5">
                  {signals.risk_signals.map((sig, idx) => (
                    <div
                      key={idx}
                      className="p-3 rounded-xl bg-[#F8FBFA] border border-[#E2ECE7] flex items-center justify-between text-xs"
                    >
                      <span className="font-semibold text-[#0F2922] capitalize">
                        {sig.signal_name?.replace(/_/g, ' ')}
                      </span>
                      <div className="flex items-center gap-2.5 font-mono">
                        <span className="text-[#5A7168]">{sig.count}</span>
                        <span className="px-2 py-0.5 rounded-full bg-rose-50 text-rose-700 border border-rose-200 font-bold text-[11px]">
                          {sig.percentage_of_flagged?.toFixed(0)}%
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm space-y-3">
              <h3 className="text-sm font-bold text-[#0F2922] flex items-center gap-2 border-b border-[#EEF4F1] pb-3">
                <ShieldCheck className="w-4 h-4 text-emerald-600" /> Trust Signal Distribution
              </h3>
              {!signals?.trust_signals?.length ? (
                <p className="text-xs text-[#5A7168] text-center py-4">No trust signal data available.</p>
              ) : (
                <div className="space-y-2.5">
                  {signals.trust_signals.map((sig, idx) => (
                    <div
                      key={idx}
                      className="p-3 rounded-xl bg-[#F8FBFA] border border-[#E2ECE7] flex items-center justify-between text-xs"
                    >
                      <span className="font-semibold text-[#0F2922] capitalize">
                        {sig.signal_name?.replace(/_/g, ' ')}
                      </span>
                      <div className="flex items-center gap-2.5 font-mono">
                        <span className="text-[#5A7168]">{sig.count}</span>
                        <span className="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 font-bold text-[11px]">
                          {sig.percentage_of_flagged?.toFixed(0)}%
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Merchant Risk Clusters */}
          <div className="bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm space-y-3">
            <h3 className="text-sm font-bold text-[#0F2922] flex items-center gap-2 border-b border-[#EEF4F1] pb-3">
              <Store className="w-4 h-4 text-[#0D5C43]" /> Merchant Pattern Risk Clusters
            </h3>
            {!merchants?.merchants?.length ? (
              <p className="text-xs text-[#5A7168] text-center py-4">No merchant data available.</p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                {merchants.merchants.slice(0, 6).map((mer, idx) => (
                  <div
                    key={idx}
                    className="p-3.5 rounded-xl bg-[#F8FBFA] border border-[#E2ECE7] flex items-center justify-between text-xs"
                  >
                    <div>
                      <span className="font-bold text-[#0F2922] block">{mer.business_name || mer.merchant_id}</span>
                      <span className="text-[11px] font-mono text-[#5A7168]">{mer.merchant_id}</span>
                    </div>
                    <div className="text-right font-mono">
                      <span className="text-rose-600 font-bold block">{mer.risk_rate_pct?.toFixed(1) ?? 0}% Risk</span>
                      <span className="text-[11px] text-[#5A7168]">{mer.transaction_count} txns</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
