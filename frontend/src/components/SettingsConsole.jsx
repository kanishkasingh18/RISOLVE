import React from 'react';
import { Server, CheckCircle2, AlertTriangle, User as UserIcon, ShieldCheck } from 'lucide-react';
import DemoSimulationControl from './DemoSimulationControl';
import DemoCaseCenter from './DemoCaseCenter';

export default function SettingsConsole({
  currentUser,
  healthStatus,
  readinessData,
  onSelectDemoCase,
}) {
  const components = readinessData?.components || {};

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#0F2922] tracking-tight">Settings &amp; System Readiness</h1>
        <p className="text-sm text-[#5A7168] mt-0.5">
          Operator identity, live component readiness, and controlled demo simulation tools.
        </p>
      </div>

      {/* Account + System Readiness Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Account Card */}
        <div className="lg:col-span-5 bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm space-y-4">
          <div className="flex items-center gap-2.5 border-b border-[#EEF4F1] pb-3">
            <div className="p-2 rounded-xl bg-emerald-50 text-[#0D5C43]">
              <UserIcon className="w-4 h-4" />
            </div>
            <h2 className="text-sm font-bold text-[#0F2922]">Operator Account</h2>
          </div>

          <div className="space-y-3 text-xs">
            <div className="flex justify-between py-2 border-b border-[#F4F8F6]">
              <span className="text-[#5A7168]">Display Name</span>
              <span className="font-semibold text-[#0F2922]">{currentUser?.display_name || 'N/A'}</span>
            </div>
            <div className="flex justify-between py-2 border-b border-[#F4F8F6]">
              <span className="text-[#5A7168]">Username</span>
              <span className="font-mono font-semibold text-[#0F2922]">@{currentUser?.username || 'user'}</span>
            </div>
            <div className="flex justify-between py-2 border-b border-[#F4F8F6]">
              <span className="text-[#5A7168]">Assigned Role</span>
              <span className="px-2.5 py-0.5 rounded-full bg-emerald-50 text-[#0D5C43] border border-emerald-200 font-semibold">
                {currentUser?.role || 'READ_ONLY'}
              </span>
            </div>
            <div className="flex justify-between py-2">
              <span className="text-[#5A7168]">Auth Mode</span>
              <span className="font-mono font-semibold text-[#0F2922]">
                {(readinessData?.auth_mode || healthStatus?.auth_mode || 'UNKNOWN').toUpperCase()}
              </span>
            </div>
          </div>
        </div>

        {/* System Readiness Card */}
        <div className="lg:col-span-7 bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm space-y-4">
          <div className="flex items-center justify-between border-b border-[#EEF4F1] pb-3">
            <div className="flex items-center gap-2.5">
              <div className="p-2 rounded-xl bg-emerald-50 text-[#0D5C43]">
                <Server className="w-4 h-4" />
              </div>
              <h2 className="text-sm font-bold text-[#0F2922]">System Operational Readiness</h2>
            </div>
            <span
              className={`px-2.5 py-0.5 rounded-full text-xs font-bold uppercase border ${
                (readinessData?.status || '').toLowerCase() === 'ready'
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                  : 'bg-amber-50 text-amber-700 border-amber-200'
              }`}
            >
              {readinessData?.status || 'UNKNOWN'}
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            {[
              {
                label: 'API Liveness',
                val: (healthStatus?.status || 'unknown').toUpperCase(),
                ok: healthStatus?.status === 'healthy',
              },
              {
                label: 'Database',
                val: `${components.database?.type || 'Unknown'} (${components.database?.status || 'unknown'})`,
                ok: components.database?.status === 'connected',
              },
              {
                label: 'ML Scoring Engine',
                val: `${components.ml_model?.model_type || 'Unavailable'} (${components.ml_model?.status || 'unknown'})`,
                ok: components.ml_model?.status === 'loaded',
              },
              {
                label: 'AI Provider',
                val: `${components.ai_provider?.provider_type || 'Unavailable'} (${components.ai_provider?.configured_mode || 'unknown'})`,
                ok: components.ai_provider?.status === 'available',
              },
              {
                label: 'Realtime Event Bus',
                val: `${components.realtime_bus?.status || 'unknown'} (${components.realtime_bus?.subscriber_count ?? 0} subs)`,
                ok: components.realtime_bus?.status === 'ready',
              },
              {
                label: 'Environment',
                val: (readinessData?.environment || healthStatus?.environment || 'unknown').toUpperCase(),
                ok: true,
              },
            ].map((row) => (
              <div
                key={row.label}
                className="p-3 rounded-xl bg-[#F8FBFA] border border-[#E2ECE7] flex items-center justify-between gap-2"
              >
                <span className="text-[#5A7168] font-medium">{row.label}</span>
                <span
                  className={`font-mono font-semibold inline-flex items-center gap-1 ${
                    row.ok ? 'text-[#0D5C43]' : 'text-amber-700'
                  }`}
                >
                  {row.ok ? <CheckCircle2 className="w-3.5 h-3.5" /> : <AlertTriangle className="w-3.5 h-3.5" />}
                  {row.val}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Live Transaction Simulator */}
      <DemoSimulationControl currentUser={currentUser} />

      {/* Curated Demo Case Center */}
      <div className="pt-2">
        <div className="flex items-center gap-2 mb-3">
          <ShieldCheck className="w-4 h-4 text-[#0D5C43]" />
          <h2 className="text-base font-bold text-[#0F2922]">Curated Demo Scenarios</h2>
        </div>
        <DemoCaseCenter onSelectDemoCase={onSelectDemoCase} />
      </div>
    </div>
  );
}
