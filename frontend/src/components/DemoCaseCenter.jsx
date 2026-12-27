import React from 'react';
import { Sparkles, ArrowRight } from 'lucide-react';
import { RiskLevelBadge } from './ui/RiskPrimitives';

const DEMO_CASES = [
  {
    id: 'DEMO-RS-001',
    title: 'Low Risk Baseline Transaction',
    level: 'LOW',
    balance: 'Strong Trust / Minimal Risk',
    outcome: 'VERIFIED_LEGITIMATE',
    description: 'Standard recurring transaction from known customer and known device.',
  },
  {
    id: 'DEMO-RS-002',
    title: 'High Velocity Anomaly Burst',
    level: 'HIGH',
    balance: 'Severe Risk Signals',
    outcome: 'CONFIRMED_RISK',
    description: 'Rapid transaction burst within 10 minutes across new device IDs.',
  },
  {
    id: 'DEMO-RS-003',
    title: 'Location & Device Context Check',
    level: 'LOW',
    balance: 'Low Risk Signals',
    outcome: 'PENDING',
    description: 'Transaction with contextual location and device checks.',
  },
  {
    id: 'DEMO-RS-004',
    title: 'HERO CASE — Conflicting Risk & Trust Evidence',
    level: 'HIGH',
    balance: 'Elevated ML Risk vs. Strong Tenure Trust',
    outcome: 'VERIFIED_LEGITIMATE',
    isHero: true,
    description: 'High ML risk score triggered by amount deviation, counterbalanced by 300+ days tenure and zero disputes.',
  },
  {
    id: 'DEMO-RS-005',
    title: 'New Payment Instrument Signal',
    level: 'HIGH',
    balance: 'Moderate Risk / Unknown Instrument',
    outcome: 'PENDING',
    description: 'First-time payment instrument used on a high-value purchase.',
  },
];

export default function DemoCaseCenter({ onSelectDemoCase }) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      {DEMO_CASES.map((dc) => (
        <div
          key={dc.id}
          className={`p-5 rounded-2xl border bg-white shadow-sm flex flex-col justify-between space-y-4 ${
            dc.isHero ? 'border-amber-300 ring-1 ring-amber-200' : 'border-[#E2ECE7]'
          }`}
        >
          <div className="space-y-2">
            <div className="flex items-center justify-between gap-2">
              <span className="font-mono text-xs font-bold text-[#0D5C43] flex items-center gap-1.5">
                {dc.id}
                {dc.isHero && (
                  <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-amber-50 text-amber-700 border border-amber-200 text-[10px] font-sans font-bold">
                    <Sparkles className="w-2.5 h-2.5" /> Hero
                  </span>
                )}
              </span>
              <RiskLevelBadge level={dc.level} />
            </div>

            <h4 className="text-sm font-bold text-[#0F2922]">{dc.title}</h4>
            <p className="text-xs text-[#5A7168] leading-relaxed">{dc.description}</p>

            <div className="p-2.5 rounded-xl bg-[#F8FBFA] border border-[#E2ECE7] text-[11px] space-y-1">
              <div className="flex justify-between gap-2">
                <span className="text-[#5A7168]">Profile:</span>
                <span className="font-semibold text-[#0F2922] text-right">{dc.balance}</span>
              </div>
              <div className="flex justify-between gap-2">
                <span className="text-[#5A7168]">Expected:</span>
                <span className="font-mono font-semibold text-[#0D5C43]">{dc.outcome}</span>
              </div>
            </div>
          </div>

          <button
            onClick={() => onSelectDemoCase(dc.id)}
            className="w-full py-2 rounded-xl bg-[#0D5C43] hover:bg-[#0A4A36] text-white text-xs font-semibold inline-flex items-center justify-center gap-1.5 transition cursor-pointer"
          >
            <span>Investigate {dc.id}</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      ))}
    </div>
  );
}
