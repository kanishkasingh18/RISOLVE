import React, { useState } from 'react';
import { useRealtime } from '../realtime/useRealtime';
import { getEventHumanTitle } from '../realtime/eventTypes';
import { Bell, Radio, X, Filter } from 'lucide-react';
import { SimulatedBadge } from './ui/RiskPrimitives';

export default function LiveActivityCenter({ isOpen: controlledOpen, onOpenChange }) {
  const { events } = useRealtime();
  const [internalOpen, setInternalOpen] = useState(false);
  const [filterSeverity, setFilterSeverity] = useState('ALL');

  const isOpen = controlledOpen !== undefined ? controlledOpen : internalOpen;
  const setIsOpen = (val) => {
    if (onOpenChange) onOpenChange(val);
    setInternalOpen(val);
  };

  const filteredEvents = events.filter((e) => {
    if (filterSeverity === 'ALL') return true;
    return e.severity === filterSeverity;
  });

  const formatTime = (isoString) => {
    if (!isoString) return '';
    try {
      return new Date(isoString).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    } catch {
      return '';
    }
  };

  return (
    <>
      <button
        type="button"
        onClick={() => setIsOpen(true)}
        className="relative p-2 rounded-xl bg-[#F4F8F6] hover:bg-[#E7F1EC] border border-[#E2ECE7] text-[#0F2922] transition cursor-pointer"
        title="Open Live Risk Activity Stream"
        aria-label="Open Live Risk Activity Stream"
      >
        <Bell className="w-4 h-4" />
        {events.length > 0 && (
          <span className="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-rose-500 text-white text-[10px] font-bold flex items-center justify-center">
            {events.length > 99 ? '99+' : events.length}
          </span>
        )}
      </button>

      {isOpen && (
        <div className="fixed inset-0 z-50 bg-[#0F2922]/30 backdrop-blur-xs flex justify-end">
          <div className="w-full max-w-md bg-white border-l border-[#E2ECE7] h-full flex flex-col shadow-2xl">
            <div className="p-4 border-b border-[#E2ECE7] flex items-center justify-between bg-[#F8FBFA]">
              <div className="flex items-center gap-2.5">
                <div className="p-2 bg-emerald-50 border border-emerald-200 rounded-xl text-[#0D5C43]">
                  <Radio className="w-4 h-4" />
                </div>
                <div>
                  <h2 className="text-sm font-bold text-[#0F2922]">Live Risk Activity</h2>
                  <p className="text-[11px] text-[#5A7168]">Real-time SSE event telemetry</p>
                </div>
              </div>
              <button
                onClick={() => setIsOpen(false)}
                className="p-1.5 rounded-lg text-[#5A7168] hover:text-[#0F2922] hover:bg-[#E7F1EC] cursor-pointer"
                aria-label="Close activity drawer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="px-4 py-2.5 border-b border-[#E2ECE7] bg-white flex items-center justify-between text-xs">
              <div className="flex items-center gap-1.5 text-[#5A7168]">
                <Filter className="w-3.5 h-3.5" />
                <span>Severity:</span>
              </div>
              <div className="flex gap-1">
                {['ALL', 'INFO', 'WARNING', 'HIGH', 'CRITICAL'].map((sev) => (
                  <button
                    key={sev}
                    onClick={() => setFilterSeverity(sev)}
                    className={`px-2 py-0.5 rounded-lg text-[10px] font-bold transition cursor-pointer ${
                      filterSeverity === sev
                        ? 'bg-[#0D5C43] text-white'
                        : 'bg-[#F4F8F6] text-[#5A7168] hover:text-[#0F2922]'
                    }`}
                  >
                    {sev}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex-1 overflow-y-auto p-4 space-y-2.5">
              {filteredEvents.length === 0 ? (
                <div className="text-center py-12 text-[#5A7168] text-xs">
                  No events match the selected filter.
                </div>
              ) : (
                filteredEvents.map((evt) => {
                  const title = getEventHumanTitle(evt.event_type, evt.payload);
                  const isSim = Boolean(evt.payload?.is_simulation || evt.transaction_id?.startsWith('SIM-TX-'));
                  const sevBadge =
                    evt.severity === 'CRITICAL' || evt.severity === 'HIGH'
                      ? 'bg-rose-50 text-rose-700 border-rose-200'
                      : evt.severity === 'WARNING'
                      ? 'bg-amber-50 text-amber-700 border-amber-200'
                      : 'bg-emerald-50 text-emerald-700 border-emerald-200';

                  return (
                    <div
                      key={evt.event_id}
                      className="p-3 bg-[#F8FBFA] rounded-xl border border-[#E2ECE7] space-y-1.5"
                    >
                      <div className="flex items-center justify-between text-[11px]">
                        <span className="text-[#5A7168] font-mono">{formatTime(evt.event_timestamp)}</span>
                        <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${sevBadge}`}>
                          {evt.severity}
                        </span>
                      </div>
                      <div className="text-xs font-semibold text-[#0F2922]">{title}</div>
                      <div className="flex items-center justify-between text-[11px] pt-1 border-t border-[#E2ECE7]">
                        <span className="font-mono text-[#0D5C43]">{evt.event_type}</span>
                        {evt.transaction_id && (
                          <span className="inline-flex items-center gap-1 font-mono font-bold text-[#0F2922]">
                            {evt.transaction_id}
                            {isSim && <SimulatedBadge />}
                          </span>
                        )}
                      </div>
                    </div>
                  );
                })
              )}
            </div>

            <div className="p-3 border-t border-[#E2ECE7] bg-[#F8FBFA] text-[11px] text-[#5A7168] flex items-center justify-between font-mono">
              <span>Total events: {events.length}</span>
              <span>SSE Stream</span>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
