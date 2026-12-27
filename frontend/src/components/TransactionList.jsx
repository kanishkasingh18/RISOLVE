import React, { useState, useMemo } from 'react';
import { Search, Sparkles, AlertCircle, ArrowUpDown, Eye, X, ChevronLeft, ChevronRight } from 'lucide-react';
import { RiskLevelBadge, CaseStatusBadge, SimulatedBadge } from './ui/RiskPrimitives';
import { getRiskLevel } from './ui/riskUtils';

const PAGE_SIZE = 10;

export default function TransactionList({ transactions = [], selectedTxId, onSelect, externalSearch = '' }) {
  const [searchTerm, setSearchTerm] = useState(externalSearch);
  const [riskFilter, setRiskFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [sortBy, setSortBy] = useState('NEWEST');
  const [page, setPage] = useState(1);

  const filteredAndSorted = useMemo(() => {
    let list = transactions.filter((t) => {
      const q = searchTerm.toLowerCase().trim();
      if (q) {
        const txId = (t.transaction_id || '').toLowerCase();
        const custId = (t.customer_id || '').toLowerCase();
        const merchId = (t.merchant_id || '').toLowerCase();
        if (!txId.includes(q) && !custId.includes(q) && !merchId.includes(q)) {
          return false;
        }
      }

      if (riskFilter === 'HIGH') return getRiskLevel(t.ml_risk_probability) === 'HIGH';
      if (riskFilter === 'MEDIUM') return getRiskLevel(t.ml_risk_probability) === 'MEDIUM';
      if (riskFilter === 'LOW') return getRiskLevel(t.ml_risk_probability) === 'LOW';
      if (riskFilter === 'CONFLICT') return t.conflicting_evidence === true;
      if (riskFilter === 'SIMULATED') return Boolean(t.is_simulated || t.transaction_id?.startsWith('SIM-TX-'));

      return true;
    });

    if (statusFilter !== 'ALL') {
      list = list.filter((t) => t.case_status === statusFilter);
    }

    return [...list].sort((a, b) => {
      if (sortBy === 'HIGHEST_RISK') return (b.ml_risk_probability ?? 0) - (a.ml_risk_probability ?? 0);
      if (sortBy === 'PRIORITY') return (b.priority_score ?? 0) - (a.priority_score ?? 0);
      if (sortBy === 'OLDEST_PENDING') return new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime();
      return new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime();
    });
  }, [transactions, searchTerm, riskFilter, statusFilter, sortBy]);

  const totalPages = Math.max(1, Math.ceil(filteredAndSorted.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const pagedItems = filteredAndSorted.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE);

  const handleResetFilters = () => {
    setSearchTerm('');
    setRiskFilter('ALL');
    setStatusFilter('ALL');
    setPage(1);
  };

  return (
    <div className="space-y-5">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-[#0F2922] tracking-tight">Investigation Workbench</h1>
        <p className="text-sm text-[#5A7168] mt-0.5">
          Review and investigate flagged, simulated, and incoming transactions.
        </p>
      </div>

      {/* Filter Toolbar */}
      <div className="bg-white border border-[#E2ECE7] rounded-2xl p-4 shadow-sm flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5 flex-1">
          <div className="relative flex-1 min-w-[210px] max-w-sm">
            <Search className="w-4 h-4 absolute left-3 top-2.5 text-[#5A7168]" />
            <input
              type="text"
              placeholder="Search by Transaction, Customer, Merchant..."
              className="w-full pl-9 pr-8 py-2 bg-[#F8FBFA] border border-[#D4E3DC] rounded-xl text-xs text-[#0F2922] placeholder-[#8CA39A] focus:outline-none focus:border-[#0D5C43]"
              value={searchTerm}
              onChange={(e) => {
                setSearchTerm(e.target.value);
                setPage(1);
              }}
            />
            {searchTerm && (
              <button
                onClick={() => setSearchTerm('')}
                className="absolute right-2.5 top-2 text-[#5A7168] hover:text-[#0F2922] cursor-pointer"
                aria-label="Clear search"
              >
                <X className="w-4 h-4" />
              </button>
            )}
          </div>

          <select
            value={riskFilter}
            onChange={(e) => {
              setRiskFilter(e.target.value);
              setPage(1);
            }}
            className="bg-[#F8FBFA] border border-[#D4E3DC] rounded-xl px-3 py-2 text-xs font-medium text-[#0F2922] focus:outline-none focus:border-[#0D5C43]"
          >
            <option value="ALL">All Risk Levels</option>
            <option value="HIGH">High Risk (≥70%)</option>
            <option value="MEDIUM">Medium Risk (40–69%)</option>
            <option value="LOW">Low Risk (&lt;40%)</option>
            <option value="CONFLICT">Trust Conflicts</option>
            <option value="SIMULATED">Simulated Only (SIM)</option>
          </select>

          <select
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
            className="bg-[#F8FBFA] border border-[#D4E3DC] rounded-xl px-3 py-2 text-xs font-medium text-[#0F2922] focus:outline-none focus:border-[#0D5C43]"
          >
            <option value="ALL">All Statuses</option>
            <option value="NEW">Pending (New)</option>
            <option value="INVESTIGATING">Investigating</option>
            <option value="REVIEW_READY">Review Ready</option>
            <option value="REVIEWED">Reviewed</option>
          </select>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <ArrowUpDown className="w-3.5 h-3.5 text-[#5A7168]" />
          <span className="text-xs text-[#5A7168]">Sort by:</span>
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            className="bg-[#F8FBFA] border border-[#D4E3DC] rounded-xl px-3 py-2 text-xs font-medium text-[#0F2922] focus:outline-none focus:border-[#0D5C43]"
          >
            <option value="NEWEST">Newest First</option>
            <option value="HIGHEST_RISK">Highest Risk</option>
            <option value="PRIORITY">Priority Score</option>
            <option value="OLDEST_PENDING">Oldest First</option>
          </select>
        </div>
      </div>

      {/* Table Card */}
      <div className="bg-white border border-[#E2ECE7] rounded-2xl shadow-sm overflow-hidden">
        {pagedItems.length === 0 ? (
          <div className="p-12 text-center space-y-3">
            <AlertCircle className="w-8 h-8 mx-auto text-[#8CA39A]" />
            <p className="text-sm font-semibold text-[#0F2922]">No transactions match your filters</p>
            <p className="text-xs text-[#5A7168]">Try adjusting the risk level, status filter, or search query.</p>
            {(searchTerm || riskFilter !== 'ALL' || statusFilter !== 'ALL') && (
              <button
                onClick={handleResetFilters}
                className="px-4 py-2 rounded-xl bg-[#0D5C43] text-white text-xs font-semibold hover:bg-[#0A4A36] transition cursor-pointer"
              >
                Reset Filters
              </button>
            )}
          </div>
        ) : (
          <>
            {/* Desktop & Tablet Table */}
            <div className="hidden md:block overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="bg-[#F8FBFA] border-b border-[#E2ECE7] text-[11px] font-semibold text-[#5A7168] uppercase tracking-wider">
                    <th className="py-3.5 px-5">Txn ID</th>
                    <th className="py-3.5 px-4">Amount</th>
                    <th className="py-3.5 px-4">Risk Score</th>
                    <th className="py-3.5 px-4">Risk Level</th>
                    <th className="py-3.5 px-4">Date &amp; Time</th>
                    <th className="py-3.5 px-4">Status</th>
                    <th className="py-3.5 px-5 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EEF4F1] text-xs">
                  {pagedItems.map((tx) => {
                    const isSelected = selectedTxId === tx.transaction_id;
                    const isHero = tx.transaction_id === 'DEMO-RS-004';
                    const isSim = Boolean(tx.is_simulated || tx.transaction_id?.startsWith('SIM-TX-'));
                    const mlProbPct = tx.ml_risk_probability != null ? Math.round(tx.ml_risk_probability * 100) : 0;

                    return (
                      <tr
                        key={tx.transaction_id}
                        onClick={() => onSelect(tx.transaction_id)}
                        className={`cursor-pointer transition ${isSelected ? 'bg-[#EDF7F2]' : 'hover:bg-[#F8FBFA]'
                          }`}
                      >
                        <td className="py-3.5 px-5 font-mono font-semibold text-[#0F2922]">
                          <div className="flex items-center gap-2 flex-wrap">
                            <span>{tx.transaction_id}</span>
                            {isHero && (
                              <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-amber-50 text-amber-700 border border-amber-200 text-[10px] font-sans font-bold">
                                <Sparkles className="w-2.5 h-2.5" /> Hero
                              </span>
                            )}
                            {isSim && <SimulatedBadge />}
                          </div>
                        </td>
                        <td className="py-3.5 px-4 font-mono font-semibold text-[#0F2922]">
                          ₹{Number(tx.amount || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                        </td>
                        <td className="py-3.5 px-4 font-mono font-bold text-[#0F2922]">{mlProbPct}%</td>
                        <td className="py-3.5 px-4">
                          <RiskLevelBadge probability={tx.ml_risk_probability} />
                        </td>
                        <td className="py-3.5 px-4 text-[#5A7168] whitespace-nowrap">
                          {new Date(tx.timestamp).toLocaleString([], {
                            month: 'short',
                            day: 'numeric',
                            hour: '2-digit',
                            minute: '2-digit',
                          })}
                        </td>
                        <td className="py-3.5 px-4">
                          <CaseStatusBadge status={tx.case_status} />
                        </td>
                        <td className="py-3.5 px-5 text-right">
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              onSelect(tx.transaction_id);
                            }}
                            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#F4F8F6] hover:bg-[#0D5C43] text-[#0F2922] hover:text-white border border-[#E2ECE7] font-semibold transition cursor-pointer"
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

            {/* Mobile Card List */}
            <div className="md:hidden divide-y divide-[#EEF4F1]">
              {pagedItems.map((tx) => {
                const isSim = Boolean(tx.is_simulated || tx.transaction_id?.startsWith('SIM-TX-'));
                const mlProbPct = tx.ml_risk_probability != null ? Math.round(tx.ml_risk_probability * 100) : 0;
                return (
                  <div
                    key={tx.transaction_id}
                    onClick={() => onSelect(tx.transaction_id)}
                    className="p-4 hover:bg-[#F8FBFA] cursor-pointer space-y-2"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-1.5 font-mono text-xs font-bold text-[#0F2922]">
                        <span>{tx.transaction_id}</span>
                        {isSim && <SimulatedBadge />}
                      </div>
                      <span className="font-mono text-sm font-bold text-[#0F2922]">
                        ₹{Number(tx.amount || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                      </span>
                    </div>
                    <div className="flex items-center justify-between text-xs">
                      <div className="flex items-center gap-2">
                        <RiskLevelBadge probability={tx.ml_risk_probability} />
                        <span className="font-mono font-semibold text-[#5A7168]">{mlProbPct}% ML</span>
                      </div>
                      <CaseStatusBadge status={tx.case_status} />
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Pagination Footer */}
            <div className="px-5 py-3.5 bg-[#F8FBFA] border-t border-[#E2ECE7] flex items-center justify-between text-xs text-[#5A7168]">
              <span>
                Showing {(safePage - 1) * PAGE_SIZE + 1}–{Math.min(safePage * PAGE_SIZE, filteredAndSorted.length)} of{' '}
                {filteredAndSorted.length} cases
              </span>
              <div className="flex items-center gap-1.5">
                <button
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  disabled={safePage <= 1}
                  className="p-1.5 rounded-lg border border-[#D4E3DC] bg-white hover:bg-[#F4F8F6] disabled:opacity-40 cursor-pointer"
                  aria-label="Previous page"
                >
                  <ChevronLeft className="w-4 h-4" />
                </button>
                <span className="px-2 font-semibold text-[#0F2922]">
                  Page {safePage} / {totalPages}
                </span>
                <button
                  onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                  disabled={safePage >= totalPages}
                  className="p-1.5 rounded-lg border border-[#D4E3DC] bg-white hover:bg-[#F4F8F6] disabled:opacity-40 cursor-pointer"
                  aria-label="Next page"
                >
                  <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
