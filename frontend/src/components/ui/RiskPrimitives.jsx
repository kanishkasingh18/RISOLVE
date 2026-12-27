import React from 'react';
import { getRiskLevel } from './riskUtils';

export function RiskLevelBadge({ probability, level }) {
  const resolved = (level || getRiskLevel(probability)).toUpperCase();
  const styles =
    resolved === 'HIGH' || resolved === 'CRITICAL'
      ? 'bg-rose-50 text-rose-700 border-rose-200'
      : resolved === 'MEDIUM'
      ? 'bg-amber-50 text-amber-700 border-amber-200'
      : 'bg-emerald-50 text-emerald-700 border-emerald-200';
  const label = resolved === 'HIGH' ? 'High' : resolved === 'MEDIUM' ? 'Medium' : resolved === 'CRITICAL' ? 'Critical' : 'Low';
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${styles}`}>
      {label}
    </span>
  );
}

export function CaseStatusBadge({ status }) {
  const s = (status || 'NEW').toUpperCase();
  const styles =
    s === 'REVIEWED'
      ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
      : s === 'REVIEW_READY'
      ? 'bg-blue-50 text-blue-700 border-blue-200'
      : s === 'INVESTIGATING'
      ? 'bg-amber-50 text-amber-700 border-amber-200'
      : 'bg-slate-100 text-slate-600 border-slate-200';
  const label =
    s === 'REVIEW_READY'
      ? 'Review Ready'
      : s === 'REVIEWED'
      ? 'Reviewed'
      : s === 'INVESTIGATING'
      ? 'Investigating'
      : 'Pending';
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${styles}`}>
      {label}
    </span>
  );
}

export function SimulatedBadge() {
  return (
    <span
      title="Synthetic simulated transaction"
      className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-mono font-bold bg-teal-50 text-teal-700 border border-teal-200"
    >
      SIM
    </span>
  );
}

export function Sparkline({ color = '#10B981', points = [18, 24, 21, 29, 26, 35, 32] }) {
  const max = Math.max(...points, 1);
  const min = Math.min(...points, 0);
  const range = max - min || 1;
  const w = 120;
  const h = 36;
  const coords = points.map((v, i) => {
    const x = (i / Math.max(points.length - 1, 1)) * w;
    const y = h - ((v - min) / range) * (h - 6) - 3;
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });
  const linePath = `M ${coords.join(' L ')}`;
  const areaPath = `${linePath} L ${w},${h} L 0,${h} Z`;

  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="w-full h-9 overflow-visible" preserveAspectRatio="none">
      <path d={areaPath} fill={color} fillOpacity="0.12" />
      <path d={linePath} fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function RiskDonutChart({ low = 0, medium = 0, high = 0, totalLabel = '0' }) {
  const total = low + medium + high;
  const r = 42;
  const c = 2 * Math.PI * r;
  const lowLen = total > 0 ? (low / total) * c : 0;
  const medLen = total > 0 ? (medium / total) * c : 0;
  const highLen = total > 0 ? (high / total) * c : 0;

  return (
    <div className="relative w-36 h-36 shrink-0 flex items-center justify-center">
      <svg viewBox="0 0 110 110" className="w-full h-full -rotate-90">
        <circle cx="55" cy="55" r={r} fill="none" stroke="#E8F0EC" strokeWidth="14" />
        {total > 0 && (
          <>
            <circle
              cx="55"
              cy="55"
              r={r}
              fill="none"
              stroke="#10B981"
              strokeWidth="14"
              strokeDasharray={`${lowLen} ${c}`}
              strokeDashoffset={0}
            />
            <circle
              cx="55"
              cy="55"
              r={r}
              fill="none"
              stroke="#F59E0B"
              strokeWidth="14"
              strokeDasharray={`${medLen} ${c}`}
              strokeDashoffset={-lowLen}
            />
            <circle
              cx="55"
              cy="55"
              r={r}
              fill="none"
              stroke="#EF4444"
              strokeWidth="14"
              strokeDasharray={`${highLen} ${c}`}
              strokeDashoffset={-(lowLen + medLen)}
            />
          </>
        )}
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
        <span className="text-xl font-bold text-[#0F2922] tabular-nums">{totalLabel}</span>
        <span className="text-[11px] font-medium text-[#5A7168]">Total</span>
      </div>
    </div>
  );
}

export function RiskScoreGauge({ scorePct = 0 }) {
  const clamped = Math.max(0, Math.min(100, Number(scorePct) || 0));
  const r = 52;
  const halfCircumference = Math.PI * r;
  const dash = (clamped / 100) * halfCircumference;
  const color = clamped >= 70 ? '#EF4444' : clamped >= 40 ? '#F59E0B' : '#10B981';
  const label = clamped >= 70 ? 'High Risk' : clamped >= 40 ? 'Medium Risk' : 'Low Risk';
  const textColor = clamped >= 70 ? 'text-rose-600' : clamped >= 40 ? 'text-amber-600' : 'text-emerald-600';

  return (
    <div className="flex flex-col items-center justify-center">
      <div className="relative w-40 h-24 flex items-end justify-center">
        <svg viewBox="0 0 130 75" className="w-full h-full overflow-visible">
          <path
            d="M 13 65 A 52 52 0 0 1 117 65"
            fill="none"
            stroke="#E8F0EC"
            strokeWidth="12"
            strokeLinecap="round"
          />
          <path
            d="M 13 65 A 52 52 0 0 1 117 65"
            fill="none"
            stroke={color}
            strokeWidth="12"
            strokeLinecap="round"
            strokeDasharray={`${dash} ${halfCircumference}`}
          />
        </svg>
        <div className="absolute bottom-1 flex flex-col items-center">
          <span className="text-3xl font-extrabold text-[#0F2922] tabular-nums leading-none">{clamped}%</span>
          <span className="text-[11px] text-[#5A7168] font-medium mt-0.5">Risk Score</span>
        </div>
      </div>
      <span className={`text-xs font-bold mt-2 ${textColor}`}>{label}</span>
      <p className="text-[10px] text-[#5A7168] text-center mt-1 max-w-[180px]">
        Model-generated risk probability, not a fraud verdict.
      </p>
    </div>
  );
}

export function ActivityTrendChart({ series = [] }) {
  if (!series || series.length === 0) {
    return (
      <div className="h-44 flex items-center justify-center text-xs text-[#5A7168] bg-[#F8FBFA] rounded-xl border border-[#E2ECE7]">
        No transaction activity trend data available for this period.
      </div>
    );
  }

  const w = 520;
  const h = 160;
  const padX = 28;
  const padY = 16;
  const plotW = w - padX * 2;
  const plotH = h - padY * 2;

  const maxVal = Math.max(...series.map((d) => Math.max(d.total || 0, d.flagged || 0)), 1);

  const toPoints = (key) =>
    series
      .map((d, i) => {
        const x = padX + (series.length === 1 ? plotW / 2 : (i / (series.length - 1)) * plotW);
        const y = padY + plotH - ((d[key] || 0) / maxVal) * plotH;
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(' L ');

  return (
    <div className="w-full">
      <svg viewBox={`0 0 ${w} ${h}`} className="w-full h-44 overflow-visible">
        {[0, 0.5, 1].map((frac, idx) => {
          const y = padY + plotH * (1 - frac);
          const val = Math.round(maxVal * frac);
          return (
            <g key={idx}>
              <line x1={padX} y1={y} x2={w - padX} y2={y} stroke="#E2ECE7" strokeDasharray="3 3" />
              <text x={padX - 6} y={y + 3} textAnchor="end" fontSize="9" fill="#5A7168">
                {val}
              </text>
            </g>
          );
        })}

        <path d={`M ${toPoints('total')}`} fill="none" stroke="#0D5C43" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
        <path d={`M ${toPoints('flagged')}`} fill="none" stroke="#EF4444" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />

        {series.map((d, i) => {
          const x = padX + (series.length === 1 ? plotW / 2 : (i / (series.length - 1)) * plotW);
          const yTotal = padY + plotH - ((d.total || 0) / maxVal) * plotH;
          const yFlag = padY + plotH - ((d.flagged || 0) / maxVal) * plotH;
          return (
            <g key={i}>
              <circle cx={x} cy={yTotal} r="3" fill="#0D5C43" />
              <circle cx={x} cy={yFlag} r="3" fill="#EF4444" />
              {i % Math.max(1, Math.ceil(series.length / 7)) === 0 && (
                <text x={x} y={h - 1} textAnchor="middle" fontSize="9" fill="#5A7168">
                  {d.label}
                </text>
              )}
            </g>
          );
        })}
      </svg>
    </div>
  );
}
