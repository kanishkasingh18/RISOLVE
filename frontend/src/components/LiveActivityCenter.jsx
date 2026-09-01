import React, { useState } from 'react';
import { useRealtime } from '../realtime/RealtimeContext';
import { SEVERITY_CONFIG, getEventHumanTitle } from '../realtime/eventTypes';
import { Activity, Radio, X, Filter } from 'lucide-react';

export default function LiveActivityCenter() {
  const { events, lastEvent } = useRealtime();
  const [isOpen, setIsOpen] = useState(false);
  const [filterSeverity, setFilterSeverity] = useState('ALL');

  const filteredEvents = events.filter((e) => {
    if (filterSeverity === 'ALL') return true;
    return e.severity === filterSeverity;
  });

  const latestEventTitle = lastEvent ? getEventHumanTitle(lastEvent.event_type, lastEvent.payload) : 'Waiting for risk events...';
  const latestSeverity = lastEvent?.severity || 'INFO';
  const severityStyle = SEVERITY_CONFIG[latestSeverity] || SEVERITY_CONFIG.INFO;

  const formatTime = (isoString) => {
    if (!isoString) return '';
    try {
      const date = new Date(isoString);
      return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    } catch {
      return '';
    }
  };

  return (
    <>
      {/* Compact Global Header Activity Ticker */}
      <div className="hidden lg:flex items-center gap-2.5 bg-slate-950/70 border border-slate-800/80 rounded-xl px-3 py-1.5 backdrop-blur-md">
        <div className="flex items-center gap-1.5">
          <span className={`w-2 h-2 rounded-full ${severityStyle.dotClass}`} />
          <Activity className="w-3.5 h-3.5 text-slate-400" />
        </div>

        <div className="max-w-[280px] xl:max-w-[380px] truncate text-xs text-slate-300 font-mono">
          {lastEvent ? (
            <span className="truncate">
              <span className="text-slate-500 mr-1.5">{formatTime(lastEvent.event_timestamp)}</span>
              <span className="font-semibold text-slate-200">{latestEventTitle}</span>
            </span>
          ) : (
            <span className="text-slate-500 italic">Listening for live operations stream...</span>
          )}
        </div>

        <button
          onClick={() => setIsOpen(true)}
          className="ml-2 text-[11px] font-mono font-bold uppercase tracking-wider text-indigo-400 hover:text-indigo-300 hover:bg-indigo-500/10 px-2 py-0.5 rounded transition flex items-center gap-1"
        >
          <span>Activity</span>
          <span className="bg-indigo-500/20 text-indigo-300 px-1.5 py-0.2 rounded-full text-[10px]">
            {events.length}
          </span>
        </button>
      </div>

      {/* Expanded Live Activity Drawer / Modal */}
      {isOpen && (
        <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex justify-end">
          <div className="w-full max-w-xl bg-slate-900 border-l border-slate-800 h-full flex flex-col shadow-2xl animate-in slide-in-from-right duration-200">
            {/* Drawer Header */}
            <div className="p-4 border-b border-slate-800 flex items-center justify-between bg-slate-950/50">
              <div className="flex items-center gap-2.5">
                <div className="p-2 bg-indigo-500/10 border border-indigo-500/20 rounded-xl text-indigo-400">
                  <Radio className="w-4 h-4 animate-pulse" />
                </div>
                <div>
                  <h2 className="text-sm font-black font-mono tracking-tight text-white flex items-center gap-2">
                    LIVE RISK EVENT TELEMETRY
                    <span className="text-[10px] bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 px-2 py-0.5 rounded font-sans">
                      STREAM ACTIVE
                    </span>
                  </h2>
                  <p className="text-[11px] text-slate-400">Real-time operational event bus logging</p>
                </div>
              </div>

              <button
                onClick={() => setIsOpen(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Filters Bar */}
            <div className="px-4 py-2.5 border-b border-slate-800/80 bg-slate-950/30 flex items-center justify-between text-xs">
              <div className="flex items-center gap-1.5 text-slate-400">
                <Filter className="w-3.5 h-3.5" />
                <span className="font-mono text-[11px]">Filter Severity:</span>
              </div>
              <div className="flex gap-1">
                {['ALL', 'INFO', 'WARNING', 'HIGH', 'CRITICAL'].map((sev) => (
                  <button
                    key={sev}
                    onClick={() => setFilterSeverity(sev)}
                    className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold transition ${
                      filterSeverity === sev
                        ? 'bg-indigo-600 text-white'
                        : 'bg-slate-800/60 text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    {sev}
                  </button>
                ))}
              </div>
            </div>

            {/* Event List */}
            <div className="flex-1 overflow-y-auto p-4 space-y-2.5 font-mono">
              {filteredEvents.length === 0 ? (
                <div className="text-center py-12 text-slate-500 text-xs font-sans">
                  No events match the selected severity filter.
                </div>
              ) : (
                filteredEvents.map((evt) => {
                  const title = getEventHumanTitle(evt.event_type, evt.payload);
                  const sevStyle = SEVERITY_CONFIG[evt.severity] || SEVERITY_CONFIG.INFO;

                  return (
                    <div
                      key={evt.event_id}
                      className="p-3 bg-slate-950/60 rounded-xl border border-slate-800/80 hover:border-slate-700 transition space-y-1.5"
                    >
                      <div className="flex items-center justify-between text-[11px]">
                        <span className="text-slate-500">{formatTime(evt.event_timestamp)}</span>
                        <div className="flex items-center gap-2">
                          <span className={`text-[10px] font-bold px-2 py-0.5 rounded border ${sevStyle.badgeClass}`}>
                            {evt.severity}
                          </span>
                          <span className="text-slate-400 bg-slate-800 px-1.5 py-0.5 rounded text-[10px]">
                            {evt.actor_type}
                          </span>
                        </div>
                      </div>

                      <div className="text-xs font-semibold text-slate-200 font-sans">{title}</div>

                      <div className="flex items-center justify-between text-[11px] text-slate-400 pt-1 border-t border-slate-900">
                        <span className="text-indigo-400">{evt.event_type}</span>
                        {evt.transaction_id && (
                          <span className="text-slate-300 font-bold bg-indigo-500/10 px-1.5 py-0.5 rounded">
                            {evt.transaction_id}
                          </span>
                        )}
                      </div>
                    </div>
                  );
                })
              )}
            </div>

            {/* Footer */}
            <div className="p-3 border-t border-slate-800 bg-slate-950/80 text-[11px] text-slate-400 flex items-center justify-between font-mono">
              <span>Total events received: {events.length}</span>
              <span className="text-slate-500">SSE Event Bus</span>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
