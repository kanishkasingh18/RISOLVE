import React, { useMemo } from 'react';
import {
  ArrowLeftRight,
  AlertTriangle,
  Scale,
  Clock,
  ArrowRight,
  Eye,
  ShieldCheck,
  BellRing,
} from 'lucide-react';
import {
  RiskLevelBadge,
  CaseStatusBadge,
  SimulatedBadge,
  Sparkline,
  RiskDonutChart,
  ActivityTrendChart,
} from './ui/RiskPrimitives';
import { getRiskLevel } from './ui/riskUtils';
import { useRealtime } from '../realtime/useRealtime';
import { getEventHumanTitle } from '../realtime/eventTypes';

export default function OverviewDashboard({
  currentUser,
  transactions = [],
  overviewMetrics = null,
  onOpenTransaction,
  onNavigate,
  onOpenActivityDrawer,
}) {
  const { events } = useRealtime();

  const stats = useMemo(() => {
    let high = 0;
    let medium = 0;
    let low = 0;
    let pending = 0;

    transactions.forEach((t) => {
      const lvl = getRiskLevel(t.ml_risk_probability);
      if (lvl === 'HIGH') high += 1;
      else if (lvl === 'MEDIUM') medium += 1;
      else low += 1;
      if (t.case_status !== 'REVIEWED') pending += 1;
    });

    const totalQueue = transactions.length || 1;
    return {
      high,
      medium,
      low,
      pending,
      lowPct: ((low / totalQueue) * 100).toFixed(1),
      medPct: ((medium / totalQueue) * 100).toFixed(1),
      highPct: ((high / totalQueue) * 100).toFixed(1),
    };
  }, [transactions]);

  const trendSeries = useMemo(() => {
    if (!transactions.length) return [];
    const buckets = new Map();
    [...transactions]
      .sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp))
      .forEach((tx) => {
        const d = new Date(tx.timestamp);
        const key = d.toISOString().slice(0, 10);
        const label = d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
        if (!buckets.has(key)) buckets.set(key, { label, total: 0, flagged: 0 });
        const item = buckets.get(key);
        item.total += 1;
        if ((tx.ml_risk_probability ?? 0) >= 0.4) item.flagged += 1;
      });
    return Array.from(buckets.values()).slice(-7);
  }, [transactions]);

  const recentTransactions = useMemo(
    () =>
      [...transactions]
        .sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp))
        .slice(0, 5),
    [transactions]
  );

  const recentAlerts = useMemo(() => {
    const sseAlerts = events
      .filter((e) => ['HIGH', 'CRITICAL', 'WARNING'].includes(e.severity) || e.event_type === 'TRANSACTION_RECEIVED')
      .slice(0, 4)
      .map((e) => ({
        id: e.event_id,
        transactionId: e.transaction_id,
        severity: e.severity === 'CRITICAL' || e.severity === 'HIGH' ? 'HIGH' : 'MEDIUM',
        title: getEventHumanTitle(e.event_type, e.payload),
        time: new Date(e.event_timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        isSimulated: Boolean(e.payload?.is_simulation || e.transaction_id?.startsWith('SIM-TX-')),
      }));

    if (sseAlerts.length > 0) return sseAlerts;

    return transactions
      .filter((t) => (t.ml_risk_probability ?? 0) >= 0.4)
      .slice(0, 4)
      .map((t) => ({
        id: t.transaction_id,
        transactionId: t.transaction_id,
        severity: getRiskLevel(t.ml_risk_probability),
        title: `ML risk score ${Math.round((t.ml_risk_probability ?? 0) * 100)}% (${t.payment_method})`,
        time: new Date(t.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        isSimulated: Boolean(t.is_simulated || t.transaction_id?.startsWith('SIM-TX-')),
      }));
  }, [events, transactions]);

  const firstName = (currentUser?.display_name || currentUser?.username || 'Operator').split(' ')[0];

  return (
    <div className="space-y-6">
      {/* Greeting Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#0F2922] tracking-tight">
            Good day, {firstName}!
          </h1>
          <p className="text-sm text-[#5A7168] mt-0.5">
            Here&apos;s an overview of your transaction activity and risk insights.
          </p>
        </div>
        <button
          onClick={() => onNavigate('workbench')}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-white border border-[#E2ECE7] text-xs font-semibold text-[#0F2922] hover:bg-[#F4F8F6] transition self-start sm:self-auto cursor-pointer"
        >
          <span>Open Workbench Queue</span>
          <ArrowRight className="w-3.5 h-3.5 text-[#0D5C43]" />
        </button>
      </div>

      {/* 4 KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="bg-white border border-[#E2ECE7] rounded-2xl p-4 shadow-sm flex flex-col justify-between">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-emerald-50 text-[#0D5C43]">
              <ArrowLeftRight className="w-4 h-4" />
            </div>
            <span className="text-xs font-semibold text-[#5A7168]">Total Transactions</span>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-2xl font-extrabold text-[#0F2922] tabular-nums">
              {overviewMetrics?.total_transactions != null
                ? overviewMetrics.total_transactions.toLocaleString()
                : transactions.length.toLocaleString()}
            </span>
            <span className="text-[11px] font-medium text-emerald-700">Live DB</span>
          </div>
          <div className="mt-2">
            <Sparkline
              color="#10B981"
              points={trendSeries.length >= 2 ? trendSeries.map((d) => d.total) : [0, transactions.length]}
            />
          </div>
        </div>

        <div className="bg-white border border-[#E2ECE7] rounded-2xl p-4 shadow-sm flex flex-col justify-between">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-rose-50 text-rose-600">
              <AlertTriangle className="w-4 h-4" />
            </div>
            <span className="text-xs font-semibold text-[#5A7168]">Elevated Risk</span>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-2xl font-extrabold text-[#0F2922] tabular-nums">
              {overviewMetrics?.elevated_risk_count != null
                ? overviewMetrics.elevated_risk_count.toLocaleString()
                : stats.high}
            </span>
            <span className="text-[11px] font-medium text-rose-600">ML Flagged</span>
          </div>
          <div className="mt-2">
            <Sparkline
              color="#EF4444"
              points={trendSeries.length >= 2 ? trendSeries.map((d) => d.flagged) : [0, stats.high + stats.medium]}
            />
          </div>
        </div>

        <div className="bg-white border border-[#E2ECE7] rounded-2xl p-4 shadow-sm flex flex-col justify-between">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-amber-50 text-amber-600">
              <Scale className="w-4 h-4" />
            </div>
            <span className="text-xs font-semibold text-[#5A7168]">Trust Conflicts</span>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-2xl font-extrabold text-[#0F2922] tabular-nums">
              {overviewMetrics?.conflicting_count != null
                ? overviewMetrics.conflicting_count.toLocaleString()
                : '—'}
            </span>
            <span className="text-[11px] font-medium text-amber-700">Needs Review</span>
          </div>
          <div className="mt-2">
            <Sparkline
              color="#F59E0B"
              points={
                trendSeries.length >= 2
                  ? trendSeries.map((d) => Math.max(0, d.flagged - 1))
                  : [0, overviewMetrics?.conflicting_count ?? 0]
              }
            />
          </div>
        </div>

        <div className="bg-white border border-[#E2ECE7] rounded-2xl p-4 shadow-sm flex flex-col justify-between">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-teal-50 text-teal-700">
              <Clock className="w-4 h-4" />
            </div>
            <span className="text-xs font-semibold text-[#5A7168]">Pending in Queue</span>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-2xl font-extrabold text-[#0F2922] tabular-nums">
              {stats.pending.toLocaleString()}
            </span>
            <span className="text-[11px] font-medium text-teal-700">Active Queue</span>
          </div>
          <div className="mt-2">
            <Sparkline
              color="#0D9488"
              points={trendSeries.length >= 2 ? trendSeries.map((d) => d.total - d.flagged) : [0, stats.pending]}
            />
          </div>
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Risk Distribution Donut */}
        <div className="lg:col-span-5 bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm">
          <h2 className="text-base font-bold text-[#0F2922] mb-4">Transaction Risk Overview</h2>
          <div className="flex flex-col sm:flex-row items-center gap-6">
            <RiskDonutChart
              low={stats.low}
              medium={stats.medium}
              high={stats.high}
              totalLabel={String(transactions.length)}
            />
            <div className="flex-1 space-y-3 w-full">
              <div className="flex items-center justify-between text-xs">
                <span className="flex items-center gap-2 text-[#0F2922] font-medium">
                  <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" /> Low Risk
                </span>
                <span className="font-semibold text-[#5A7168] tabular-nums">
                  {stats.low} ({stats.lowPct}%)
                </span>
              </div>
              <div className="flex items-center justify-between text-xs">
                <span className="flex items-center gap-2 text-[#0F2922] font-medium">
                  <span className="w-2.5 h-2.5 rounded-full bg-amber-500" /> Medium Risk
                </span>
                <span className="font-semibold text-[#5A7168] tabular-nums">
                  {stats.medium} ({stats.medPct}%)
                </span>
              </div>
              <div className="flex items-center justify-between text-xs">
                <span className="flex items-center gap-2 text-[#0F2922] font-medium">
                  <span className="w-2.5 h-2.5 rounded-full bg-rose-500" /> High Risk
                </span>
                <span className="font-semibold text-[#5A7168] tabular-nums">
                  {stats.high} ({stats.highPct}%)
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* Transaction Activity Trend */}
        <div className="lg:col-span-7 bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
            <h2 className="text-base font-bold text-[#0F2922]">Transaction Activity Trend</h2>
            <div className="flex items-center gap-4 text-xs text-[#5A7168]">
              <span className="flex items-center gap-1.5">
                <span className="w-2.5 h-2.5 rounded-full bg-[#0D5C43]" /> Queue Volume
              </span>
              <span className="flex items-center gap-1.5">
                <span className="w-2.5 h-2.5 rounded-full bg-rose-500" /> Flagged (≥40% ML)
              </span>
            </div>
          </div>
          <ActivityTrendChart series={trendSeries} />
        </div>
      </div>

      {/* Bottom Row: Recent Transactions + Recent Risk Alerts */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-7 bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-bold text-[#0F2922]">Recent Transactions</h2>
            <button
              onClick={() => onNavigate('workbench')}
              className="text-xs font-semibold text-[#0D5C43] hover:underline flex items-center gap-1 cursor-pointer"
            >
              <span>View All</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>

          {recentTransactions.length === 0 ? (
            <div className="py-8 text-center text-xs text-[#5A7168]">No transactions in queue yet.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="border-b border-[#E2ECE7] text-[11px] font-semibold text-[#5A7168] uppercase">
                    <th className="py-2.5 pr-3">Transaction ID</th>
                    <th className="py-2.5 px-3">Amount</th>
                    <th className="py-2.5 px-3">Risk Score</th>
                    <th className="py-2.5 px-3">Risk Level</th>
                    <th className="py-2.5 px-3">Status</th>
                    <th className="py-2.5 pl-3 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EEF4F1] text-xs">
                  {recentTransactions.map((tx) => {
                    const pct = Math.round((tx.ml_risk_probability ?? 0) * 100);
                    return (
                      <tr key={tx.transaction_id} className="hover:bg-[#F8FBFA] transition">
                        <td className="py-3 pr-3 font-mono font-semibold text-[#0F2922]">
                          <div className="flex items-center gap-1.5">
                            <span>{tx.transaction_id}</span>
                            {(tx.is_simulated || tx.transaction_id?.startsWith('SIM-TX-')) && <SimulatedBadge />}
                          </div>
                        </td>
                        <td className="py-3 px-3 font-mono text-[#0F2922]">
                          ₹{Number(tx.amount || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                        </td>
                        <td className="py-3 px-3 font-mono font-bold text-[#0F2922]">{pct}%</td>
                        <td className="py-3 px-3">
                          <RiskLevelBadge probability={tx.ml_risk_probability} />
                        </td>
                        <td className="py-3 px-3">
                          <CaseStatusBadge status={tx.case_status} />
                        </td>
                        <td className="py-3 pl-3 text-right">
                          <button
                            onClick={() => onOpenTransaction(tx.transaction_id)}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-[#F4F8F6] hover:bg-[#0D5C43] text-[#0F2922] hover:text-white font-semibold transition cursor-pointer"
                            title="Investigate transaction"
                          >
                            <Eye className="w-3.5 h-3.5" />
                            <span>View</span>
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Recent Risk Alerts */}
        <div className="lg:col-span-5 bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm flex flex-col">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-bold text-[#0F2922] flex items-center gap-2">
              <BellRing className="w-4 h-4 text-rose-500" /> Recent Risk Alerts
            </h2>
            <button
              onClick={onOpenActivityDrawer}
              className="text-xs font-semibold text-[#0D5C43] hover:underline flex items-center gap-1 cursor-pointer"
            >
              <span>View All</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="space-y-3 flex-1">
            {recentAlerts.length === 0 ? (
              <div className="py-8 text-center text-xs text-[#5A7168]">No active alerts detected.</div>
            ) : (
              recentAlerts.map((alert) => (
                <div
                  key={alert.id}
                  onClick={() => alert.transactionId && onOpenTransaction(alert.transactionId)}
                  className="p-3 rounded-xl bg-[#F8FBFA] border border-[#E2ECE7] hover:border-[#0D5C43]/40 transition cursor-pointer flex items-start justify-between gap-3"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-bold text-[#0F2922] truncate">
                        {alert.transactionId || 'SYSTEM'}
                      </span>
                      <RiskLevelBadge level={alert.severity} />
                      {alert.isSimulated && <SimulatedBadge />}
                    </div>
                    <p className="text-xs text-[#5A7168] mt-1 truncate">{alert.title}</p>
                  </div>
                  <span className="text-[11px] text-[#5A7168] shrink-0 font-mono">{alert.time}</span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Bottom CTA Banner */}
      <div className="bg-gradient-to-r from-[#E6F4EE] via-[#ECF7F2] to-[#DDF0E7] border border-[#C6E3D5] rounded-2xl p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-3.5">
          <div className="w-10 h-10 rounded-full bg-[#0D5C43] text-white flex items-center justify-center shrink-0">
            <ShieldCheck className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-[#0F2922]">Stay ahead of risk with RISOLVE</h3>
            <p className="text-xs text-[#5A7168]">Monitor. Investigate. Resolve.</p>
          </div>
        </div>
        <button
          onClick={() => onNavigate('workbench')}
          className="px-4 py-2.5 rounded-xl bg-[#0D5C43] hover:bg-[#0A4A36] text-white text-xs font-semibold transition inline-flex items-center gap-2 self-start sm:self-auto cursor-pointer"
        >
          <span>Go to Investigation</span>
          <ArrowRight className="w-3.5 h-3.5" />
        </button>
      </div>
    </div>
  );
}
