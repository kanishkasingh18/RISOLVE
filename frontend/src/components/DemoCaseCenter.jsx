import React, { useState } from 'react';
import { 
  Sparkles, 
  Play, 
  FileText, 
  ArrowRight,
  HelpCircle,
  UserCheck,
  Scale,
  Zap
} from 'lucide-react';

const DEMO_CASES = [
  {
    id: "DEMO-RS-001",
    title: "Low Risk Baseline Transaction",
    mlScore: "21%",
    priority: "LOW",
    status: "NEW",
    outcome: "VERIFIED_LEGITIMATE",
    balance: "Strong Trust / Minimal Risk",
    description: "Standard recurring transaction from known customer and known device."
  },
  {
    id: "DEMO-RS-002",
    title: "High Velocity Anomaly Burst",
    mlScore: "97%",
    priority: "CRITICAL",
    status: "INVESTIGATING",
    outcome: "CONFIRMED_RISK",
    balance: "Severe Risk Signals",
    description: "Rapid transaction burst within 10 minutes across new device IDs."
  },
  {
    id: "DEMO-RS-003",
    title: "Location & Device Anomaly",
    mlScore: "1%",
    priority: "LOW",
    status: "REVIEW_READY",
    outcome: "PENDING",
    balance: "Low Risk Signals",
    description: "Transaction initiated from unfamiliar IP country with new device ID."
  },
  {
    id: "DEMO-RS-004",
    title: "HERO CASE — Conflicting Risk & Trust Evidence",
    mlScore: "83%",
    priority: "HIGH",
    status: "REVIEW_READY",
    outcome: "VERIFIED_LEGITIMATE",
    balance: "Elevated ML Risk vs. Strong Tenure Trust",
    isHero: true,
    description: "High ML risk score (83%) triggered by amount deviation, but customer has 300+ days tenure and zero historical disputes."
  },
  {
    id: "DEMO-RS-005",
    title: "New Payment Instrument Signal",
    mlScore: "100%",
    priority: "HIGH",
    status: "NEW",
    outcome: "PENDING",
    balance: "Moderate Risk / Unknown Instrument",
    description: "First-time payment instrument used on a high-value purchase."
  }
];

const GUIDED_STEPS = [
  {
    step: 1,
    title: "Select Hero Case (DEMO-RS-004)",
    icon: FileText,
    detail: "Choose DEMO-RS-004 from the list. This case represents the core RISOLVE value proposition: resolving evidence conflicts where ML model risk clashes with customer trust."
  },
  {
    step: 2,
    title: "Inspect Evidence Conflicts",
    icon: Scale,
    detail: "Review side-by-side Risk Evidence vs Trust Evidence cards. Observe how the 78% ML score is counterbalanced by 300+ days tenure."
  },
  {
    step: 3,
    title: "Review AI Risk Reasoning",
    icon: Sparkles,
    detail: "Read the advisory AI Risk Assessment card recommending MANUAL REVIEW rather than automated payment blocking."
  },
  {
    step: 4,
    title: "Execute Human Decision",
    icon: UserCheck,
    detail: "Select ALLOW with mandatory override reason 'STRONG_TRUST_EVIDENCE'. Record final outcome as VERIFIED LEGITIMATE."
  },
  {
    step: 5,
    title: "Ask Copilot & Audit Trail",
    icon: HelpCircle,
    detail: "Consult Copilot for grounded explanations and observe the append-only audit trail update in real time."
  }
];

export default function DemoCaseCenter({ onSelectDemoCase }) {
  const [activeWalkthroughStep, setActiveWalkthroughStep] = useState(0);

  return (
    <div className="flex-1 overflow-y-auto bg-slate-950 p-6 space-y-6 max-w-7xl mx-auto w-full font-sans">
      {/* Title Header */}
      <div className="bg-gradient-to-r from-slate-900 via-slate-900 to-indigo-950/40 border border-slate-800 p-6 rounded-2xl backdrop-blur-md flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <div className="p-3 bg-amber-500/20 text-amber-300 border border-amber-500/30 rounded-2xl shrink-0">
            <Sparkles className="w-6 h-6 text-amber-400" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-xl font-black text-white tracking-tight font-mono">DEMO CASE CENTER</h1>
              <span className="text-[10px] font-mono px-2.5 py-0.5 rounded bg-amber-500/20 text-amber-300 border border-amber-500/30 font-bold">
                5 Curated Scenarios
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-1">
              Explore pre-built evaluation scenarios demonstrating RISOLVE&apos;s context-aware risk resolution workflow.
            </p>
          </div>
        </div>

        <button
          onClick={() => onSelectDemoCase('DEMO-RS-004')}
          className="px-5 py-2.5 bg-amber-500 hover:bg-amber-400 text-slate-950 font-black text-xs rounded-xl shadow-lg shadow-amber-500/20 transition-all flex items-center gap-2 shrink-0 cursor-pointer"
        >
          <Play className="w-4 h-4 fill-slate-950" />
          <span>Launch Hero Case (DEMO-RS-004)</span>
        </button>
      </div>

      {/* Guided Walkthrough Step Bar */}
      <div className="bg-slate-900/90 border border-slate-800 p-5 rounded-2xl space-y-4">
        <div className="flex items-center justify-between border-b border-slate-800 pb-3">
          <span className="text-xs font-extrabold text-white uppercase tracking-wider font-mono flex items-center gap-2">
            <Zap className="w-4 h-4 text-amber-400" /> GUIDED DEMONSTRATION WORKFLOW
          </span>
          <span className="text-[10px] font-mono text-slate-400">Step {activeWalkthroughStep + 1} of {GUIDED_STEPS.length}</span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-5 gap-2">
          {GUIDED_STEPS.map((st, idx) => {
            const Icon = st.icon;
            const isActive = activeWalkthroughStep === idx;
            return (
              <button
                key={idx}
                onClick={() => setActiveWalkthroughStep(idx)}
                className={`p-3 rounded-xl border text-left transition-all cursor-pointer ${
                  isActive 
                    ? 'bg-amber-500/15 border-amber-500/40 text-amber-300' 
                    : 'bg-slate-950 border-slate-800 text-slate-400 hover:border-slate-700'
                }`}
              >
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-[10px] font-mono font-bold px-1.5 py-0.5 rounded bg-slate-900 border border-slate-800">
                    #{st.step}
                  </span>
                  <Icon className="w-3.5 h-3.5" />
                </div>
                <p className="text-xs font-bold truncate">{st.title}</p>
              </button>
            );
          })}
        </div>

        <div className="p-4 bg-slate-950 border border-amber-500/20 rounded-xl flex items-start gap-3">
          <div className="p-2 bg-amber-500/10 text-amber-400 rounded-lg shrink-0">
            <Sparkles className="w-4 h-4" />
          </div>
          <div>
            <h4 className="text-xs font-bold text-amber-300 font-mono">
              STEP {GUIDED_STEPS[activeWalkthroughStep].step}: {GUIDED_STEPS[activeWalkthroughStep].title}
            </h4>
            <p className="text-xs text-slate-300 mt-1 leading-relaxed">
              {GUIDED_STEPS[activeWalkthroughStep].detail}
            </p>
          </div>
        </div>
      </div>

      {/* Grid of 5 Demo Case Cards */}
      <div className="space-y-4">
        <h3 className="text-xs font-extrabold text-white uppercase tracking-wider font-mono">
          CURATED DEMO SCENARIO CASES
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {DEMO_CASES.map((dc) => (
            <div
              key={dc.id}
              className={`p-5 rounded-2xl border flex flex-col justify-between space-y-4 transition-all ${
                dc.isHero
                  ? 'bg-gradient-to-b from-slate-900 to-amber-950/20 border-amber-500/40 shadow-xl glow-conflict'
                  : 'bg-slate-900/90 border-slate-800 hover:border-slate-700'
              }`}
            >
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="font-mono text-xs font-bold text-amber-400 flex items-center gap-1.5">
                    {dc.id}
                    {dc.isHero && (
                      <span className="px-1.5 py-0.5 bg-amber-500/20 text-amber-300 text-[9px] rounded font-bold uppercase">
                        HERO CASE
                      </span>
                    )}
                  </span>
                  <span className={`text-[10px] font-mono font-bold px-2 py-0.5 rounded ${
                    Number(dc.mlScore.replace('%', '')) >= 70 ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30' : 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
                  }`}>
                    ML Risk {dc.mlScore}
                  </span>
                </div>

                <h4 className="text-sm font-bold text-white mb-1.5">{dc.title}</h4>
                <p className="text-xs text-slate-400 leading-relaxed mb-3">{dc.description}</p>
                
                <div className="p-2.5 bg-slate-950 rounded-xl border border-slate-800 text-[11px] font-mono text-slate-300 space-y-1">
                  <div className="flex justify-between">
                    <span className="text-slate-500">Balance profile:</span>
                    <span className="text-amber-300 font-semibold">{dc.balance}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">Expected verdict:</span>
                    <span className="text-emerald-400 font-semibold">{dc.outcome}</span>
                  </div>
                </div>
              </div>

              <button
                onClick={() => onSelectDemoCase(dc.id)}
                className={`w-full py-2.5 rounded-xl font-bold text-xs font-mono transition-all flex items-center justify-center gap-2 cursor-pointer ${
                  dc.isHero
                    ? 'bg-amber-500 hover:bg-amber-400 text-slate-950 shadow-md shadow-amber-500/20'
                    : 'bg-indigo-600 hover:bg-indigo-500 text-white'
                }`}
              >
                <span>Investigate {dc.id}</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
