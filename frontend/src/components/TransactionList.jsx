import React, { useState, useMemo } from 'react';
import { Search, Sparkles, AlertCircle, Clock, ArrowUpDown, Filter, X } from 'lucide-react';

export default function TransactionList({ transactions, selectedTxId, onSelect }) {
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL'); // ALL | NEW | INVESTIGATING | REVIEW_READY | REVIEWED | ELEVATED_RISK | CONFLICT | NEEDS_REVIEW
  const [sortBy, setSortBy] = useState('NEWEST'); // NEWEST | HIGHEST_RISK | OLDEST_PENDING | PRIORITY

  const filteredAndSorted = useMemo(() => {
    let list = transactions.filter(t => {
      const q = searchTerm.toLowerCase().trim();
      if (!q) return true;
      const txId = (t.transaction_id || '').toLowerCase();
      const custId = (t.customer_id || '').toLowerCase();
      const merchId = (t.merchant_id || '').toLowerCase();
      return txId.includes(q) || custId.includes(q) || merchId.includes(q);
    });

    // Apply Filter Pills
    if (statusFilter === 'NEW') {
      list = list.filter(t => t.case_status === 'NEW');
    } else if (statusFilter === 'INVESTIGATING') {
      list = list.filter(t => t.case_status === 'INVESTIGATING');
    } else if (statusFilter === 'REVIEW_READY') {
      list = list.filter(t => t.case_status === 'REVIEW_READY');
    } else if (statusFilter === 'REVIEWED') {
      list = list.filter(t => t.case_status === 'REVIEWED');
    } else if (statusFilter === 'ELEVATED_RISK') {
      list = list.filter(t => (t.ml_risk_probability ?? 0) >= 0.4 || (t.priority_score ?? 0) >= 50);
    } else if (statusFilter === 'CONFLICT') {
      list = list.filter(t => t.conflicting_evidence === true);
    } else if (statusFilter === 'NEEDS_REVIEW') {
      list = list.filter(t => t.ai_recommendation === 'MANUAL_REVIEW' || t.case_status === 'REVIEW_READY');
    }

    // Apply Sorting
    return [...list].sort((a, b) => {
      if (sortBy === 'HIGHEST_RISK') {
        return (b.ml_risk_probability ?? 0) - (a.ml_risk_probability ?? 0);
      } else if (sortBy === 'PRIORITY') {
        return (b.priority_score ?? 0) - (a.priority_score ?? 0);
      } else if (sortBy === 'OLDEST_PENDING') {
        const aTime = new Date(a.timestamp).getTime();
        const bTime = new Date(b.timestamp).getTime();
        return aTime - bTime;
      } else {
        // NEWEST
        const aTime = new Date(a.timestamp).getTime();
        const bTime = new Date(b.timestamp).getTime();
        return bTime - aTime;
      }
    });
  }, [transactions, searchTerm, statusFilter, sortBy]);

  const filterPills = [
    { id: 'ALL', label: 'All Cases' },
    { id: 'NEW', label: 'New' },
    { id: 'REVIEW_READY', label: 'Review Ready' },
    { id: 'REVIEWED', label: 'Reviewed' },
    { id: 'ELEVATED_RISK', label: 'Elevated Risk' },
    { id: 'CONFLICT', label: 'Conflict' },
    { id: 'NEEDS_REVIEW', label: 'Needs Action' },
  ];

  return (
    <div className="flex flex-col h-full bg-slate-950 border-r border-slate-800/80">
      {/* Search & Header Control Area */}
      <div className="p-3.5 border-b border-slate-800 bg-slate-900/90 backdrop-blur-md sticky top-0 z-10 space-y-2.5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1.5 text-xs font-mono font-bold text-slate-300">
            <Filter className="w-3.5 h-3.5 text-indigo-400" />
            <span>CASE QUEUE</span>
            <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-400 font-normal">
              {filteredAndSorted.length}
            </span>
          </div>
          
          {/* Sorting Dropdown */}
          <div className="flex items-center gap-1">
            <ArrowUpDown className="w-3 h-3 text-slate-500" />
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              className="bg-slate-950 text-slate-300 text-[11px] font-mono border border-slate-800 rounded px-1.5 py-1 focus:outline-none focus:border-indigo-500"
            >
              <option value="NEWEST">Newest</option>
              <option value="HIGHEST_RISK">Highest Risk</option>
              <option value="PRIORITY">Priority Score</option>
              <option value="OLDEST_PENDING">Oldest Pending</option>
            </select>
          </div>
        </div>

        {/* Search Input */}
        <div className="relative">
          <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-500" />
          <input 
            type="text"
            placeholder="Search Tx, Customer, Merchant..."
            className="w-full pl-8 pr-7 py-1.5 bg-slate-950 border border-slate-800 rounded-lg text-xs font-mono text-slate-200 placeholder-slate-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 focus:border-indigo-500 transition-all"
            value={searchTerm}
            onChange={e => setSearchTerm(e.target.value)}
          />
          {searchTerm && (
            <button
              onClick={() => setSearchTerm('')}
              className="absolute right-2.5 top-2 text-slate-500 hover:text-slate-300"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          )}
        </div>

        {/* Filter Pills Scroll Container */}
        <div className="flex items-center gap-1 overflow-x-auto pb-1 no-scrollbar text-[10px] font-mono">
          {filterPills.map(pill => (
            <button
              key={pill.id}
              onClick={() => setStatusFilter(pill.id)}
              className={`px-2 py-0.5 rounded whitespace-nowrap font-medium transition-all cursor-pointer ${
                statusFilter === pill.id
                  ? 'bg-indigo-600 text-white font-bold shadow-sm'
                  : 'bg-slate-950 text-slate-400 border border-slate-800/80 hover:text-slate-200 hover:bg-slate-900'
              }`}
            >
              {pill.label}
            </button>
          ))}
        </div>
      </div>
      
      {/* Transaction List Items */}
      <div className="divide-y divide-slate-800/60 overflow-y-auto flex-1">
        {filteredAndSorted.length === 0 ? (
          <div className="p-8 text-center text-slate-500 text-xs font-mono space-y-2">
            <AlertCircle className="w-6 h-6 mx-auto text-slate-600" />
            <p>No cases match your filters.</p>
            {(searchTerm || statusFilter !== 'ALL') && (
              <button
                onClick={() => { setSearchTerm(''); setStatusFilter('ALL'); }}
                className="px-3 py-1 bg-indigo-600/20 text-indigo-300 border border-indigo-500/30 rounded text-[11px] hover:bg-indigo-600/30 cursor-pointer"
              >
                Reset Filters
              </button>
            )}
          </div>
        ) : (
          filteredAndSorted.map(tx => {
            const isSelected = selectedTxId === tx.transaction_id;
            const isHero = tx.transaction_id === 'DEMO-RS-004';
            const mlProbPct = tx.ml_risk_probability != null ? Math.round(tx.ml_risk_probability * 100) : null;
            
            return (
              <div 
                key={tx.transaction_id}
                onClick={() => onSelect(tx.transaction_id)}
                className={`p-3 cursor-pointer transition-all duration-150 relative font-sans ${
                  isSelected 
                    ? 'bg-indigo-950/40 border-l-2 border-indigo-500' 
                    : 'hover:bg-slate-900/60 border-l-2 border-transparent'
                }`}
              >
                <div className="flex justify-between items-start mb-1">
                  <div className="flex items-center gap-1.5">
                    <span className={`font-mono text-xs font-bold ${isSelected ? 'text-indigo-300' : 'text-slate-200'}`}>
                      {tx.transaction_id}
                    </span>
                    {isHero && (
                      <span className="px-1.5 py-0.2 bg-amber-500/20 text-amber-300 border border-amber-500/30 rounded text-[9px] font-mono font-bold flex items-center gap-0.5">
                        <Sparkles className="w-2.5 h-2.5 text-amber-400" /> Hero
                      </span>
                    )}
                  </div>
                  <span className="text-xs font-bold text-slate-100 font-mono">
                    ₹{tx.amount.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                  </span>
                </div>

                <div className="flex items-center justify-between text-[10px] text-slate-400 mt-1.5 font-mono">
                  <span className="flex items-center gap-1 text-slate-500">
                    <Clock className="w-3 h-3 text-slate-500" />
                    {new Date(tx.timestamp).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}
                  </span>

                  <div className="flex items-center gap-1.5">
                    {mlProbPct != null && (
                      <span className={`px-1.5 py-0.2 rounded text-[10px] font-bold ${
                        mlProbPct >= 70 ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30' :
                        mlProbPct >= 40 ? 'bg-amber-500/20 text-amber-300 border border-amber-500/30' :
                        'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
                      }`}>
                        {mlProbPct}% ML
                      </span>
                    )}

                    <span className={`px-2 py-0.2 rounded text-[10px] font-bold uppercase border ${
                      tx.case_status === 'REVIEWED' ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20' :
                      tx.case_status === 'REVIEW_READY' ? 'bg-indigo-500/10 text-indigo-400 border-indigo-500/20' :
                      tx.case_status === 'INVESTIGATING' ? 'bg-purple-500/10 text-purple-400 border-purple-500/20 animate-pulse' :
                      'bg-slate-900 text-slate-400 border-slate-800'
                    }`}>
                      {tx.case_status.replace('_', ' ')}
                    </span>
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
