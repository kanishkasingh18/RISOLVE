import React, { useState } from 'react';
import { Bot, Send, Sparkles, Loader2, ArrowRight, ShieldCheck } from 'lucide-react';
import { askCopilot } from '../api/api';
import { SimulatedBadge } from './ui/RiskPrimitives';

const QUICK_PROMPTS = [
  'Why was this transaction flagged?',
  'What evidence suggests this could be legitimate?',
  'What information is missing?',
  'Why is RISOLVE recommending manual review?',
  'Summarize the investigation findings',
];

export default function CopilotConsole({
  transactions = [],
  selectedTxId,
  onSelectTxId,
  onOpenInWorkbench,
}) {
  const activeTxId = selectedTxId || transactions[0]?.transaction_id || 'DEMO-RS-004';
  const [question, setQuestion] = useState('');
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleAsk = async (qStr) => {
    const query = (qStr || question).trim();
    if (!query || !activeTxId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await askCopilot(activeTxId, query);
      setHistory((prev) => [
        ...prev,
        {
          id: `${Date.now()}`,
          txId: activeTxId,
          question: query,
          response: res,
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ]);
      setQuestion('');
    } catch (err) {
      setError(err.message || 'Copilot failed to respond.');
    } finally {
      setLoading(false);
    }
  };

  const activeTx = transactions.find((t) => t.transaction_id === activeTxId);

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#0F2922] tracking-tight">RISOLVE Copilot</h1>
          <p className="text-sm text-[#5A7168] mt-0.5">
            Your evidence-grounded AI assistant for transaction risk insights (advisory only).
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={activeTxId}
            onChange={(e) => onSelectTxId(e.target.value)}
            className="bg-white border border-[#D4E3DC] rounded-xl px-3 py-2 text-xs font-mono font-semibold text-[#0F2922] focus:outline-none focus:border-[#0D5C43]"
          >
            {transactions.length === 0 ? (
              <option value="DEMO-RS-004">DEMO-RS-004</option>
            ) : (
              transactions.map((tx) => (
                <option key={tx.transaction_id} value={tx.transaction_id}>
                  {tx.transaction_id} ({Math.round((tx.ml_risk_probability ?? 0) * 100)}% ML)
                </option>
              ))
            )}
          </select>

          <button
            onClick={() => onOpenInWorkbench(activeTxId)}
            className="px-3.5 py-2 rounded-xl bg-white border border-[#E2ECE7] hover:bg-[#F4F8F6] text-xs font-semibold text-[#0F2922] inline-flex items-center gap-1.5 cursor-pointer"
          >
            <span>Open Case</span>
            <ArrowRight className="w-3.5 h-3.5 text-[#0D5C43]" />
          </button>
        </div>
      </div>

      <div className="bg-white border border-[#E2ECE7] rounded-2xl shadow-sm overflow-hidden grid grid-cols-1 lg:grid-cols-12 min-h-[520px]">
        {/* Left Conversation Area */}
        <div className="lg:col-span-8 flex flex-col justify-between p-5 sm:p-6">
          <div className="space-y-4 flex-1 overflow-y-auto pr-1">
            {/* Greeting Card */}
            <div className="flex items-start gap-3">
              <div className="w-9 h-9 rounded-xl bg-emerald-50 border border-emerald-200 text-[#0D5C43] flex items-center justify-center shrink-0">
                <Bot className="w-5 h-5" />
              </div>
              <div className="bg-[#F4F8F6] border border-[#E2ECE7] rounded-2xl px-4 py-3 text-xs text-[#0F2922] space-y-2 max-w-xl">
                <div className="flex items-center gap-2 font-semibold">
                  <span>Hello! I&apos;m RISOLVE Copilot. Inspecting</span>
                  <span className="font-mono text-[#0D5C43]">{activeTxId}</span>
                  {(activeTx?.is_simulated || activeTxId?.startsWith('SIM-TX-')) && <SimulatedBadge />}
                </div>
                <p className="text-[#5A7168]">
                  Ask a question or pick a prompt below. I only cite verified case evidence and never execute automated blocks or refunds.
                </p>
              </div>
            </div>

            {/* Quick Prompt Chips */}
            <div className="flex flex-wrap gap-2 pl-12">
              {QUICK_PROMPTS.map((p) => (
                <button
                  key={p}
                  type="button"
                  onClick={() => handleAsk(p)}
                  disabled={loading}
                  className="px-3 py-1.5 rounded-xl bg-white hover:bg-[#EDF7F2] border border-[#D4E3DC] text-xs font-medium text-[#0F2922] transition cursor-pointer"
                >
                  {p}
                </button>
              ))}
            </div>

            {error && (
              <div className="ml-12 p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700">
                {error}
              </div>
            )}

            {/* Chat History */}
            {history.map((item) => (
              <div key={item.id} className="space-y-3 pt-2">
                <div className="flex justify-end">
                  <div className="bg-[#0D5C43] text-white rounded-2xl px-4 py-2.5 text-xs max-w-md shadow-sm">
                    <div className="font-medium">{item.question}</div>
                    <div className="text-[10px] text-emerald-100/80 mt-1 font-mono">
                      {item.txId} • {item.time}
                    </div>
                  </div>
                </div>

                <div className="flex items-start gap-3">
                  <div className="w-8 h-8 rounded-xl bg-emerald-50 border border-emerald-200 text-[#0D5C43] flex items-center justify-center shrink-0">
                    <Sparkles className="w-4 h-4" />
                  </div>
                  <div className="bg-[#F8FBFA] border border-[#E2ECE7] rounded-2xl p-4 text-xs space-y-2.5 max-w-xl">
                    <div className="flex items-center justify-between gap-2 text-[11px]">
                      <span className="font-semibold text-[#0D5C43]">{item.response.intent}</span>
                      <span className="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 font-semibold">
                        {item.response.grounding_status}
                      </span>
                    </div>
                    <p className="text-[#0F2922] leading-relaxed">{item.response.answer}</p>
                    {item.response.cited_evidence?.length > 0 && (
                      <div className="flex flex-wrap gap-1.5 pt-1">
                        {item.response.cited_evidence.map((c, idx) => (
                          <span key={idx} className="px-2 py-0.5 rounded bg-white border border-[#D4E3DC] font-mono text-[10px] text-[#0F2922]">
                            {c}
                          </span>
                        ))}
                      </div>
                    )}
                    <p className="text-[10px] text-[#5A7168] italic">{item.response.disclaimer}</p>
                  </div>
                </div>
              </div>
            ))}

            {loading && (
              <div className="flex items-center gap-2 pl-12 text-xs text-[#5A7168]">
                <Loader2 className="w-4 h-4 animate-spin text-[#0D5C43]" />
                <span>Analyzing grounded case context...</span>
              </div>
            )}
          </div>

          {/* Input Bar */}
          <div className="mt-4 pt-4 border-t border-[#E2ECE7] flex gap-2">
            <input
              type="text"
              placeholder={`Ask anything about ${activeTxId}...`}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleAsk()}
              className="flex-1 px-4 py-2.5 bg-[#F8FBFA] border border-[#D4E3DC] rounded-xl text-xs text-[#0F2922] focus:outline-none focus:border-[#0D5C43]"
            />
            <button
              type="button"
              onClick={() => handleAsk()}
              disabled={loading || !question.trim()}
              className="px-4 py-2.5 rounded-xl bg-[#0D5C43] hover:bg-[#0A4A36] disabled:opacity-50 text-white text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer"
            >
              <Send className="w-3.5 h-3.5" />
              <span>Ask</span>
            </button>
          </div>
        </div>

        {/* Right Advisory Guardrails Panel */}
        <div className="lg:col-span-4 bg-gradient-to-b from-[#EDF7F2] to-[#E3F2EB] border-t lg:border-t-0 lg:border-l border-[#E2ECE7] p-6 flex flex-col justify-between">
          <div className="space-y-4">
            <div className="w-12 h-12 rounded-2xl bg-[#0D5C43] text-white flex items-center justify-center shadow-sm">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-[#0F2922]">Grounded Advisory Boundary</h3>
              <p className="text-xs text-[#5A7168] mt-1 leading-relaxed">
                Copilot reads only the controlled case context JSON for the selected transaction and has zero direct SQL access.
              </p>
            </div>
            <ul className="space-y-2 text-xs text-[#0F2922]">
              <li className="p-2.5 rounded-xl bg-white/80 border border-[#D4E3DC]">
                • Never alters ML risk probabilities
              </li>
              <li className="p-2.5 rounded-xl bg-white/80 border border-[#D4E3DC]">
                • Never triggers automatic blocks or refunds
              </li>
              <li className="p-2.5 rounded-xl bg-white/80 border border-[#D4E3DC]">
                • Flags missing evidence honestly
              </li>
            </ul>
          </div>
          <div className="text-[11px] text-[#5A7168] mt-6">
            Every Copilot query is logged to the case&apos;s append-only audit trail.
          </div>
        </div>
      </div>
    </div>
  );
}
