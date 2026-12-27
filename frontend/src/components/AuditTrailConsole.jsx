import React, { useState, useEffect, useCallback } from 'react';
import { History, Download, Loader2, Search, RefreshCw, ArrowRight } from 'lucide-react';
import { fetchAuditTrail } from '../api/api';
import { useRealtime } from '../realtime/useRealtime';
import { SimulatedBadge } from './ui/RiskPrimitives';

export default function AuditTrailConsole({
  transactions = [],
  selectedTxId,
  onSelectTxId,
  onOpenInWorkbench,
}) {
  const { lastEvent } = useRealtime();
  const activeTxId = selectedTxId || transactions[0]?.transaction_id || 'DEMO-RS-004';
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [filterText, setFilterText] = useState('');

  const loadTrail = useCallback(async () => {
    if (!activeTxId) return;
    setLoading(true);
    setError(null);
    try {
      const data = await fetchAuditTrail(activeTxId);
      setEvents(data || []);
    } catch (err) {
      setError(err.message || 'Failed to load audit trail.');
    } finally {
      setLoading(false);
    }
  }, [activeTxId]);

  useEffect(() => {
    loadTrail();
  }, [loadTrail]);

  useEffect(() => {
    if (lastEvent && lastEvent.transaction_id === activeTxId) {
      fetchAuditTrail(activeTxId).then((data) => setEvents(data || [])).catch(() => {});
    }
  }, [lastEvent, activeTxId]);

  const filtered = events.filter((ev) => {
    const q = filterText.toLowerCase().trim();
    if (!q) return true;
    return (
      (ev.event_type || '').toLowerCase().includes(q) ||
      (ev.description || '').toLowerCase().includes(q) ||
      (ev.actor_id || '').toLowerCase().includes(q)
    );
  });

  const sanitizeCsvCell = (val) => {
    const str = String(val ?? '');
    const escaped = /^[=+\-@\t\r]/.test(str) ? `'${str}` : str;
    return `"${escaped.replace(/"/g, '""')}"`;
  };

  const handleExportCsv = () => {
    if (!filtered.length) return;
    const header = ['timestamp', 'transaction_id', 'event_type', 'actor_type', 'actor_id', 'description'];
    const rows = filtered.map((e) => [
      sanitizeCsvCell(e.event_timestamp),
      sanitizeCsvCell(e.transaction_id),
      sanitizeCsvCell(e.event_type),
      sanitizeCsvCell(e.actor_type),
      sanitizeCsvCell(e.actor_id || ''),
      sanitizeCsvCell(e.description || ''),
    ]);
    const csv = [header.join(','), ...rows.map((r) => r.join(','))].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `audit-trail-${activeTxId}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#0F2922] tracking-tight">Audit Trail</h1>
          <p className="text-sm text-[#5A7168] mt-0.5">
            Track all investigation activities, AI assessments, and human decisions in an append-only ledger.
          </p>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          <button
            onClick={loadTrail}
            className="px-3 py-2 rounded-xl bg-white border border-[#E2ECE7] hover:bg-[#F4F8F6] text-xs font-semibold text-[#0F2922] inline-flex items-center gap-1.5 cursor-pointer"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            <span>Refresh</span>
          </button>
          <button
            onClick={handleExportCsv}
            disabled={!filtered.length}
            className="px-3.5 py-2 rounded-xl bg-[#0D5C43] hover:bg-[#0A4A36] disabled:opacity-50 text-white text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Export CSV</span>
          </button>
        </div>
      </div>

      {/* Controls */}
      <div className="bg-white border border-[#E2ECE7] rounded-2xl p-4 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5 flex-1">
          <select
            value={activeTxId}
            onChange={(e) => onSelectTxId(e.target.value)}
            className="bg-[#F8FBFA] border border-[#D4E3DC] rounded-xl px-3 py-2 text-xs font-mono font-semibold text-[#0F2922] focus:outline-none focus:border-[#0D5C43]"
          >
            {transactions.length === 0 ? (
              <option value="DEMO-RS-004">DEMO-RS-004</option>
            ) : (
              transactions.map((tx) => (
                <option key={tx.transaction_id} value={tx.transaction_id}>
                  {tx.transaction_id}
                </option>
              ))
            )}
          </select>

          <div className="relative flex-1 min-w-[200px] max-w-sm">
            <Search className="w-4 h-4 absolute left-3 top-2.5 text-[#5A7168]" />
            <input
              type="text"
              placeholder="Filter events by type, actor, description..."
              value={filterText}
              onChange={(e) => setFilterText(e.target.value)}
              className="w-full pl-9 pr-3 py-2 bg-[#F8FBFA] border border-[#D4E3DC] rounded-xl text-xs text-[#0F2922] focus:outline-none focus:border-[#0D5C43]"
            />
          </div>
        </div>

        <button
          onClick={() => onOpenInWorkbench(activeTxId)}
          className="px-3 py-2 rounded-xl bg-[#F4F8F6] hover:bg-[#E7F1EC] border border-[#E2ECE7] text-xs font-semibold text-[#0F2922] inline-flex items-center gap-1.5 self-start md:self-auto cursor-pointer"
        >
          <span>Open Case in Workbench</span>
          <ArrowRight className="w-3.5 h-3.5 text-[#0D5C43]" />
        </button>
      </div>

      {/* Table */}
      <div className="bg-white border border-[#E2ECE7] rounded-2xl shadow-sm overflow-hidden">
        {loading ? (
          <div className="p-12 flex flex-col items-center justify-center text-[#5A7168]">
            <Loader2 className="w-6 h-6 animate-spin text-[#0D5C43] mb-2" />
            <span className="text-xs">Loading audit ledger...</span>
          </div>
        ) : error ? (
          <div className="p-8 text-center text-xs text-rose-700 bg-rose-50">{error}</div>
        ) : filtered.length === 0 ? (
          <div className="p-12 text-center space-y-2 text-[#5A7168]">
            <History className="w-7 h-7 mx-auto text-[#8CA39A]" />
            <p className="text-sm font-semibold text-[#0F2922]">No audit events recorded for {activeTxId}</p>
            <p className="text-xs">Open this case in the Investigation Workbench to initiate an investigation.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-[#F8FBFA] border-b border-[#E2ECE7] text-[11px] font-semibold text-[#5A7168] uppercase">
                  <th className="py-3.5 px-5">Date &amp; Time</th>
                  <th className="py-3.5 px-4">Transaction ID</th>
                  <th className="py-3.5 px-4">Action / Event</th>
                  <th className="py-3.5 px-4">Actor</th>
                  <th className="py-3.5 px-5">Description</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EEF4F1] text-xs">
                {filtered.map((ev) => (
                  <tr key={ev.id} className="hover:bg-[#F8FBFA]">
                    <td className="py-3.5 px-5 text-[#5A7168] whitespace-nowrap font-mono">
                      {new Date(ev.event_timestamp).toLocaleString()}
                    </td>
                    <td className="py-3.5 px-4 font-mono font-semibold text-[#0F2922]">
                      <div className="flex items-center gap-1.5">
                        <span>{ev.transaction_id}</span>
                        {ev.transaction_id?.startsWith('SIM-TX-') && <SimulatedBadge />}
                      </div>
                    </td>
                    <td className="py-3.5 px-4 font-mono font-bold text-[#0D5C43]">{ev.event_type}</td>
                    <td className="py-3.5 px-4">
                      <span className="px-2 py-0.5 rounded-full bg-[#F4F8F6] border border-[#E2ECE7] text-[11px] font-semibold text-[#0F2922]">
                        {ev.actor_id || ev.actor_type}
                      </span>
                    </td>
                    <td className="py-3.5 px-5 text-[#0F2922]">{ev.description}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
