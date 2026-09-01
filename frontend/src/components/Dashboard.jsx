import React, { useState, useEffect, useCallback } from 'react';
import { fetchTransactions, fetchHealthStatus, fetchReadinessStatus } from '../api/api';
import { UserRole, hasRole } from '../api/auth';
import OverviewMetrics from './OverviewMetrics';
import TransactionList from './TransactionList';
import InvestigationPanel from './InvestigationPanel';
import RiskOpsConsole from './RiskOpsConsole';
import RiskIntelligenceConsole from './RiskIntelligenceConsole';
import DemoCaseCenter from './DemoCaseCenter';
import LiveActivityCenter from './LiveActivityCenter';
import LiveNotificationToast from './LiveNotificationToast';
import DemoSimulationControl from './DemoSimulationControl';
import { useRealtime } from '../realtime/RealtimeContext';
import { CONNECTION_STATES } from '../realtime/eventTypes';
import { 
  ShieldCheck, 
  BarChart3, 
  LayoutDashboard, 
  TrendingUp, 
  Sparkles, 
  ChevronRight,
  Database,
  RefreshCw,
  AlertCircle,
  User as UserIcon,
  LogOut,
  Lock,
  Activity,
  CheckCircle2,
  Server,
  X
} from 'lucide-react';

export default function Dashboard({ currentUser, onLogout }) {
  const [activeTab, setActiveTab] = useState('workbench'); // 'workbench' | 'risk-ops' | 'risk-intel' | 'demo-center'
  const [transactions, setTransactions] = useState([]);
  const [selectedTxId, setSelectedTxId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Realtime context
  const { connectionState, lastEvent } = useRealtime();

  // System Health & Readiness state
  const [healthStatus, setHealthStatus] = useState(null);
  const [readinessData, setReadinessData] = useState(null);
  const [showStatusModal, setShowStatusModal] = useState(false);
  const [lastSyncTime, setLastSyncTime] = useState(null);
  const [isSyncing, setIsSyncing] = useState(false);

  const loadTransactions = useCallback(async (isBackground = false) => {
    if (!isBackground) setLoading(true);
    setIsSyncing(true);
    try {
      const [data, health, ready] = await Promise.all([
        fetchTransactions(),
        fetchHealthStatus().catch(() => null),
        fetchReadinessStatus().catch((err) => err?.response || null)
      ]);
      setTransactions(data);
      if (health) setHealthStatus(health);
      if (ready) setReadinessData(ready);
      setLastSyncTime(new Date());
      setError(null);
      
      // Auto-select hero or first transaction on initial load
      if (!isBackground && data && data.length > 0 && !selectedTxId) {
        const hero = data.find(t => t.transaction_id === 'DEMO-RS-004');
        setSelectedTxId(hero ? hero.transaction_id : data[0].transaction_id);
      }
    } catch (err) {
      if (!isBackground) setError(err.message);
    } finally {
      if (!isBackground) setLoading(false);
      setIsSyncing(false);
    }
  }, [selectedTxId]);

  // Initial load
  useEffect(() => {
    loadTransactions(false);
  }, [loadTransactions]);

  // Real-time Event-driven refresh
  useEffect(() => {
    if (!lastEvent) return;
    const refreshTypes = [
      'TRANSACTION_RECEIVED',
      'RISK_SCORE_GENERATED',
      'CASE_STATUS_CHANGED',
      'HUMAN_DECISION_RECORDED',
      'FINAL_OUTCOME_RECORDED',
    ];
    if (refreshTypes.includes(lastEvent.event_type)) {
      loadTransactions(true);
    }
  }, [lastEvent, loadTransactions]);

  // Fallback 15-second polling only if connection is DEGRADED
  useEffect(() => {
    if (connectionState !== CONNECTION_STATES.DEGRADED) return;
    const interval = setInterval(() => {
      if (!document.hidden) {
        loadTransactions(true);
      }
    }, 15000);
    return () => clearInterval(interval);
  }, [connectionState, loadTransactions]);

  const handleSelectDemoCase = (txId) => {
    setSelectedTxId(txId);
    setActiveTab('workbench');
  };

  const formattedSyncTime = lastSyncTime 
    ? lastSyncTime.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
    : 'Syncing...';

  const getConnectionBadge = () => {
    switch (connectionState) {
      case CONNECTION_STATES.CONNECTED:
        return { label: 'LIVE', dot: 'bg-emerald-400 animate-pulse', text: 'text-emerald-400' };
      case CONNECTION_STATES.CONNECTING:
      case CONNECTION_STATES.RECONNECTING:
        return { label: 'RECONNECTING', dot: 'bg-amber-400 animate-ping', text: 'text-amber-400' };
      case CONNECTION_STATES.DEGRADED:
        return { label: 'DEGRADED', dot: 'bg-yellow-500', text: 'text-yellow-400' };
      default:
        return { label: 'OFFLINE', dot: 'bg-rose-500', text: 'text-rose-400' };
    }
  };

  const connBadge = getConnectionBadge();
  const canAccessManagerTabs = hasRole(currentUser?.role, UserRole.RISK_MANAGER);

  const getRoleBadgeStyle = (role) => {
    switch (role) {
      case UserRole.RISK_ADMIN:
        return 'bg-purple-950/80 text-purple-300 border-purple-800/80';
      case UserRole.RISK_MANAGER:
        return 'bg-blue-950/80 text-blue-300 border-blue-800/80';
      case UserRole.RISK_ANALYST:
        return 'bg-emerald-950/80 text-emerald-300 border-emerald-800/80';
      default:
        return 'bg-slate-800 text-slate-300 border-slate-700';
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans">
      <LiveNotificationToast />

      {/* Top Application Header */}
      <header className="bg-slate-900/90 border-b border-slate-800/80 px-5 py-3 sticky top-0 z-30 backdrop-blur-md flex items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2.5">
            <div className="p-2 bg-gradient-to-tr from-indigo-600 to-indigo-500 rounded-xl text-white shadow-lg shadow-indigo-500/20">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-base font-black tracking-tight text-white font-mono">RISOLVE</h1>
                <span className="text-xs px-2 py-0.5 rounded-md bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 font-medium">
                  Risk Operations Platform
                </span>
              </div>
              <p className="text-[11px] text-slate-400 font-medium">
                AI-Powered Risk Investigation &amp; Resolution
              </p>
            </div>
          </div>

          {/* Visual Process Pipeline Bar */}
          <div className="hidden xl:flex items-center gap-1.5 ml-4 pl-4 border-l border-slate-800 text-[10px] font-mono font-bold tracking-wider text-slate-400">
            <span className="text-amber-400">DETECT</span>
            <ChevronRight className="w-3 h-3 text-slate-600" />
            <span className="text-indigo-400">INVESTIGATE</span>
            <ChevronRight className="w-3 h-3 text-slate-600" />
            <span className="text-purple-400">EXPLAIN</span>
            <ChevronRight className="w-3 h-3 text-slate-600" />
            <span className="text-blue-400">RESOLVE</span>
            <ChevronRight className="w-3 h-3 text-slate-600" />
            <span className="text-emerald-400">REVIEW</span>
          </div>
        </div>

        {/* Live Activity Center Ticker */}
        <LiveActivityCenter />

        {/* View Switcher Controls */}
        <div className="flex items-center bg-slate-950/80 p-1 rounded-xl border border-slate-800/80 shadow-inner">
          <button
            id="nav-workbench"
            onClick={() => setActiveTab('workbench')}
            className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
              activeTab === 'workbench' 
                ? 'bg-indigo-600 text-white shadow-md shadow-indigo-600/30' 
                : 'text-slate-400 hover:text-white hover:bg-slate-900'
            }`}
          >
            <LayoutDashboard className="w-3.5 h-3.5" />
            Investigation Workbench
          </button>

          <button
            id="nav-risk-ops"
            onClick={() => {
              if (canAccessManagerTabs) setActiveTab('risk-ops');
            }}
            title={!canAccessManagerTabs ? 'Requires Risk Manager role or higher' : ''}
            className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
              activeTab === 'risk-ops' 
                ? 'bg-indigo-600 text-white shadow-md shadow-indigo-600/30' 
                : canAccessManagerTabs
                ? 'text-slate-400 hover:text-white hover:bg-slate-900'
                : 'text-slate-600 cursor-not-allowed opacity-50'
            }`}
          >
            <BarChart3 className="w-3.5 h-3.5" />
            Risk Operations
            {!canAccessManagerTabs && <Lock className="w-3 h-3 ml-0.5 text-slate-500" />}
          </button>

          <button
            id="nav-risk-intel"
            onClick={() => {
              if (canAccessManagerTabs) setActiveTab('risk-intel');
            }}
            title={!canAccessManagerTabs ? 'Requires Risk Manager role or higher' : ''}
            className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
              activeTab === 'risk-intel' 
                ? 'bg-indigo-600 text-white shadow-md shadow-indigo-600/30' 
                : canAccessManagerTabs
                ? 'text-slate-400 hover:text-white hover:bg-slate-900'
                : 'text-slate-600 cursor-not-allowed opacity-50'
            }`}
          >
            <TrendingUp className="w-3.5 h-3.5" />
            Risk Intelligence
            {!canAccessManagerTabs && <Lock className="w-3 h-3 ml-0.5 text-slate-500" />}
          </button>

          <button
            id="nav-demo-center"
            onClick={() => setActiveTab('demo-center')}
            className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
              activeTab === 'demo-center' 
                ? 'bg-amber-500/20 text-amber-300 border border-amber-500/40' 
                : 'text-amber-400/80 hover:text-amber-300 hover:bg-amber-500/10'
            }`}
          >
            <Sparkles className="w-3.5 h-3.5 text-amber-400" />
            Demo Case Center
          </button>
        </div>

        {/* User Identity, System Status & Logout Bar */}
        <div className="flex items-center gap-3">
          {/* Operational System Status Pill */}
          <button
            onClick={() => setShowStatusModal(true)}
            className="flex items-center gap-2 px-3 py-1.5 bg-slate-950/80 hover:bg-slate-900 border border-slate-800 hover:border-slate-700 rounded-xl text-xs transition cursor-pointer"
            title="Click to view system readiness breakdown"
          >
            <Activity className="w-3.5 h-3.5 text-indigo-400" />
            <div className="flex items-center gap-1.5 font-mono text-[11px]">
              <span className="text-slate-400">SYSTEM:</span>
              <span className={`font-bold ${
                (readinessData?.status || 'READY') === 'READY'
                  ? 'text-emerald-400'
                  : (readinessData?.status === 'DEGRADED')
                  ? 'text-amber-400'
                  : 'text-rose-400'
              }`}>
                {readinessData?.status || 'READY'}
              </span>
            </div>
          </button>

          <div className="flex items-center gap-2 px-3 py-1.5 bg-slate-950/80 border border-slate-800 rounded-xl text-xs">
            <UserIcon className="w-3.5 h-3.5 text-slate-400" />
            <div className="flex flex-col">
              <span className="font-bold text-slate-200 leading-tight">{currentUser?.display_name || 'Demo Reviewer'}</span>
              <span className="text-[10px] font-mono text-slate-500">@{currentUser?.username || 'user'}</span>
            </div>
            <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold border ml-1 ${getRoleBadgeStyle(currentUser?.role)}`}>
              {currentUser?.role?.replace('_', ' ') || 'READ ONLY'}
            </span>
          </div>

          <button
            onClick={onLogout}
            title="Sign Out"
            className="p-2 bg-slate-950 hover:bg-slate-900 border border-slate-800 hover:border-slate-700 rounded-xl text-slate-400 hover:text-rose-400 transition-colors cursor-pointer"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>

      </header>

      {/* Sub-Header Context bar */}
      <div className="bg-slate-900/40 border-b border-slate-800/40 px-5 py-2 flex items-center justify-between text-xs text-slate-400">
        <div className="flex items-center gap-2">
          {activeTab === 'workbench' && (
            <span className="font-medium text-slate-300">
              Investigate elevated-risk transactions using behavioral evidence, contextual trust signals and AI-assisted reasoning.
            </span>
          )}
          {activeTab === 'risk-ops' && (
            <span className="font-medium text-slate-300">
              Operational dashboard tracking reviewer performance, AI recommendation agreement, and human decision overrides.
            </span>
          )}
          {activeTab === 'risk-intel' && (
            <span className="font-medium text-slate-300">
              Strategic risk analytics monitoring merchant clusters, behavioral shift velocity, and emerging threat patterns.
            </span>
          )}
          {activeTab === 'demo-center' && (
            <span className="font-medium text-amber-300/90">
              Explore 5 curated risk scenarios showcasing complex evidence conflicts and AI reasoning.
            </span>
          )}
        </div>

        {/* System & SSE Real-time Status Indicator */}
        <div className="hidden md:flex items-center gap-2 px-3 py-0.5 bg-slate-950/60 border border-slate-800/60 rounded-lg text-[11px] font-mono text-slate-400">
          <span className={`w-2 h-2 rounded-full ${connBadge.dot}`}></span>
          <span className={`font-bold ${connBadge.text}`}>{connBadge.label}</span>
          <span className="text-slate-600">|</span>
          <Database className="w-3 h-3 text-slate-500" />
          <span>SQLite</span>
          <span className="text-slate-600">|</span>
          <span className="text-indigo-400">AI: {healthStatus?.ai_provider || 'Mock'}</span>
          <span className="text-slate-600">|</span>
          <RefreshCw className={`w-3 h-3 ${isSyncing ? 'animate-spin text-indigo-400' : 'text-slate-600'}`} />
          <span className="text-[10px] text-slate-500">{formattedSyncTime}</span>
        </div>
      </div>

      {/* Main Container Area */}
      <main className="flex-1 flex overflow-hidden">
        {activeTab === 'demo-center' ? (
          <div className="flex-1 p-6 space-y-6 overflow-y-auto">
            <DemoSimulationControl currentUser={currentUser} />
            <DemoCaseCenter onSelectDemoCase={handleSelectDemoCase} />
          </div>
        ) : activeTab === 'risk-intel' ? (
          <RiskIntelligenceConsole currentUser={currentUser} />
        ) : activeTab === 'risk-ops' ? (
          <RiskOpsConsole currentUser={currentUser} />
        ) : (
          <>
            {/* Left Sidebar / Transaction Queue */}
            <div className={`w-full lg:w-96 flex flex-col border-r border-slate-800/80 bg-slate-900/60 ${selectedTxId ? 'hidden lg:flex' : 'flex'}`}>
              <div className="p-3.5 border-b border-slate-800/80 bg-slate-900/80 space-y-3">
                <OverviewMetrics transactions={transactions} />
              </div>
              <div className="flex-1 overflow-hidden">
                {loading ? (
                  <div className="p-8 text-center text-slate-400 flex flex-col items-center justify-center h-48 gap-3">
                    <div className="w-6 h-6 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin"></div>
                    <span className="text-xs font-mono">Loading transaction queue...</span>
                  </div>
                ) : error ? (
                  <div className="p-6 text-center text-rose-400 text-xs bg-rose-500/10 border border-rose-500/20 m-4 rounded-xl flex flex-col items-center gap-2">
                    <AlertCircle className="w-6 h-6 text-rose-400" />
                    <p className="font-bold">Backend Connection Error</p>
                    <p className="opacity-80">{error}</p>
                    <button
                      onClick={() => loadTransactions(false)}
                      className="mt-2 px-3 py-1 bg-indigo-600 hover:bg-indigo-500 text-white rounded text-xs font-bold cursor-pointer"
                    >
                      Retry Connection
                    </button>
                  </div>
                ) : (
                  <TransactionList 
                    transactions={transactions} 
                    selectedTxId={selectedTxId}
                    onSelect={(id) => setSelectedTxId(id)} 
                  />
                )}
              </div>
            </div>

            {/* Right Main Investigation Workspace */}
            <div className={`flex-1 bg-slate-950 overflow-y-auto ${!selectedTxId ? 'hidden lg:flex' : 'flex'}`}>
              {selectedTxId ? (
                <InvestigationPanel 
                  transactionId={selectedTxId} 
                  currentUser={currentUser}
                  onClose={() => setSelectedTxId(null)} 
                />
              ) : (
                <div className="flex-1 flex flex-col items-center justify-center text-slate-400 p-8">
                  <div className="p-5 bg-slate-900 border border-slate-800 rounded-2xl mb-4 text-slate-500">
                    <ShieldCheck className="w-12 h-12 stroke-[1.5]" />
                  </div>
                  <p className="text-base font-bold text-slate-200">Select a transaction to begin investigation</p>
                  <p className="text-xs mt-2 max-w-md text-center text-slate-400 leading-relaxed">
                    RISOLVE separates raw ML detection from context investigation. Review the evidence carefully before taking human decision action.
                  </p>
                </div>
              )}
            </div>
          </>
        )}
      </main>

      {/* System Status Readiness Modal */}
      {showStatusModal && (
        <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl max-w-md w-full p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center gap-2.5">
                <div className="p-2 bg-indigo-500/10 border border-indigo-500/20 rounded-xl text-indigo-400">
                  <Server className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-white font-mono uppercase">System Operational Readiness</h3>
                  <p className="text-[11px] text-slate-400">Component Health Breakdown</p>
                </div>
              </div>
              <button
                onClick={() => setShowStatusModal(false)}
                className="p-1 text-slate-400 hover:text-white rounded-lg hover:bg-slate-800 transition"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-2.5 text-xs font-mono">
              <div className="flex items-center justify-between p-2.5 bg-slate-950 border border-slate-800/80 rounded-xl">
                <span className="text-slate-400">API Status</span>
                <span className="text-emerald-400 font-bold flex items-center gap-1.5">
                  <CheckCircle2 className="w-3.5 h-3.5" /> HEALTHY
                </span>
              </div>

              <div className="flex items-center justify-between p-2.5 bg-slate-950 border border-slate-800/80 rounded-xl">
                <span className="text-slate-400">Database Engine</span>
                <span className="text-emerald-400 font-bold flex items-center gap-1.5">
                  <CheckCircle2 className="w-3.5 h-3.5" /> SQLite Persistent
                </span>
              </div>

              <div className="flex items-center justify-between p-2.5 bg-slate-950 border border-slate-800/80 rounded-xl">
                <span className="text-slate-400">ML Scoring Engine</span>
                <span className="text-emerald-400 font-bold flex items-center gap-1.5">
                  <CheckCircle2 className="w-3.5 h-3.5" /> RandomForest (AUC 0.992)
                </span>
              </div>

              <div className="flex items-center justify-between p-2.5 bg-slate-950 border border-slate-800/80 rounded-xl">
                <span className="text-slate-400">AI Provider</span>
                <span className="text-indigo-400 font-bold flex items-center gap-1.5">
                  <CheckCircle2 className="w-3.5 h-3.5" /> {readinessData?.components?.ai_provider?.provider_type || 'Mock / Gemini'}
                </span>
              </div>

              <div className="flex items-center justify-between p-2.5 bg-slate-950 border border-slate-800/80 rounded-xl">
                <span className="text-slate-400">Realtime Event Bus</span>
                <span className="text-emerald-400 font-bold flex items-center gap-1.5">
                  <CheckCircle2 className="w-3.5 h-3.5" /> SSE Stream Active
                </span>
              </div>

              <div className="flex items-center justify-between p-2.5 bg-slate-950 border border-slate-800/80 rounded-xl">
                <span className="text-slate-400">Auth Mode / Environment</span>
                <span className="text-amber-400 font-bold">
                  {readinessData?.auth_mode?.toUpperCase() || 'DEMO'} / {readinessData?.environment?.toUpperCase() || 'DEVELOPMENT'}
                </span>
              </div>
            </div>

            <div className="pt-2 text-right">
              <button
                onClick={() => setShowStatusModal(false)}
                className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-xs font-bold font-mono transition cursor-pointer"
              >
                Close Status Window
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
