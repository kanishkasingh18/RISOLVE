import React, { useState, useEffect, useCallback } from 'react';
import {
  fetchTransactions,
  fetchOverviewMetrics,
  fetchHealthStatus,
  fetchReadinessStatus,
} from '../api/api';
import { UserRole, hasRole } from '../api/auth';
import OverviewDashboard from './OverviewDashboard';
import TransactionList from './TransactionList';
import InvestigationPanel from './InvestigationPanel';
import RiskIntelligenceConsole from './RiskIntelligenceConsole';
import CopilotConsole from './CopilotConsole';
import AuditTrailConsole from './AuditTrailConsole';
import SettingsConsole from './SettingsConsole';
import LiveActivityCenter from './LiveActivityCenter';
import LiveNotificationToast from './LiveNotificationToast';
import { useRealtime } from '../realtime/useRealtime';
import { CONNECTION_STATES } from '../realtime/eventTypes';
import {
  Home,
  Search,
  BarChart2,
  Sparkles,
  History,
  Settings,
  ShieldCheck,
  LogOut,
  Menu,
  X,
  Lock,
  AlertCircle,
} from 'lucide-react';

function Sidebar({
  navItems,
  activeTab,
  readinessData,
  isSystemReady,
  onNavigate,
  onCloseMobile,
}) {
  return (
    <div className="flex flex-col h-full justify-between p-4 bg-[#0A3B2C] text-white">
      <div className="space-y-6">
        {/* Brand */}
        <div className="flex items-center justify-between px-2 pt-1">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-emerald-400/20 border border-emerald-300/30 flex items-center justify-center font-black text-emerald-300">
              R
            </div>
            <span className="text-lg font-extrabold tracking-tight">RISOLVE</span>
          </div>
          <button
            onClick={onCloseMobile}
            className="lg:hidden p-1 text-emerald-200 hover:text-white"
            aria-label="Close navigation menu"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Nav Items */}
        <nav className="space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                id={`nav-${item.id}`}
                onClick={() => {
                  if (!item.locked) onNavigate(item.id);
                }}
                title={item.locked ? 'Requires Risk Manager role or higher' : item.label}
                className={`w-full flex items-center justify-between px-3.5 py-2.5 rounded-xl text-xs font-semibold transition cursor-pointer ${
                  isActive
                    ? 'bg-gradient-to-r from-[#16805E] to-[#126B4E] text-white shadow-sm'
                    : item.locked
                    ? 'text-emerald-200/40 cursor-not-allowed'
                    : 'text-emerald-100/80 hover:bg-white/10 hover:text-white'
                }`}
              >
                <span className="flex items-center gap-3">
                  <Icon className="w-4 h-4 shrink-0" />
                  <span>{item.label}</span>
                </span>
                {item.locked && <Lock className="w-3.5 h-3.5 opacity-60" />}
              </button>
            );
          })}
        </nav>
      </div>

      {/* Bottom System Readiness Card */}
      <button
        type="button"
        onClick={() => onNavigate('settings')}
        className="w-full text-left p-3.5 rounded-2xl bg-[#0F4C3A] hover:bg-[#135A45] border border-emerald-400/20 transition space-y-1.5 cursor-pointer"
      >
        <div className="flex items-center gap-2 text-emerald-300">
          <ShieldCheck className="w-4 h-4" />
          <span className="text-xs font-bold">
            System: {(readinessData?.status || 'UNKNOWN').toUpperCase()}
          </span>
        </div>
        <p className="text-[11px] text-emerald-100/75 leading-snug">
          {isSystemReady
            ? 'All risk engines and event streams are operational.'
            : 'Click to inspect component readiness.'}
        </p>
      </button>
    </div>
  );
}

export default function Dashboard({ currentUser, onLogout }) {
  const [activeTab, setActiveTab] = useState('overview'); // 'overview' | 'workbench' | 'risk-intel' | 'copilot' | 'audit' | 'settings'
  const [transactions, setTransactions] = useState([]);
  const [selectedTxId, setSelectedTxId] = useState(null);
  const [workbenchDetailOpen, setWorkbenchDetailOpen] = useState(false);
  const [globalSearch, setGlobalSearch] = useState('');
  const [workbenchSearch, setWorkbenchSearch] = useState('');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [activityDrawerOpen, setActivityDrawerOpen] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const { connectionState, lastEvent } = useRealtime();

  const [healthStatus, setHealthStatus] = useState(null);
  const [readinessData, setReadinessData] = useState(null);
  const [overviewMetrics, setOverviewMetrics] = useState(null);

  const loadTransactions = useCallback(async (isBackground = false) => {
    if (!isBackground) setLoading(true);
    try {
      const [data, metrics, health, ready] = await Promise.all([
        fetchTransactions(),
        fetchOverviewMetrics().catch(() => null),
        fetchHealthStatus().catch(() => null),
        fetchReadinessStatus().catch((err) => err?.response || null),
      ]);
      setTransactions(data);
      if (metrics) setOverviewMetrics(metrics);
      if (health) setHealthStatus(health);
      if (ready) setReadinessData(ready);
      setError(null);

      if (!isBackground && data && data.length > 0) {
        setSelectedTxId((prev) => {
          if (prev) return prev;
          const hero = data.find((t) => t.transaction_id === 'DEMO-RS-004');
          return hero ? hero.transaction_id : data[0].transaction_id;
        });
      }
    } catch (err) {
      if (!isBackground) setError(err.message);
    } finally {
      if (!isBackground) setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadTransactions(false);
  }, [loadTransactions]);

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

  useEffect(() => {
    if (connectionState !== CONNECTION_STATES.DEGRADED) return;
    const interval = setInterval(() => {
      if (!document.hidden) loadTransactions(true);
    }, 15000);
    return () => clearInterval(interval);
  }, [connectionState, loadTransactions]);

  const handleOpenTransaction = (txId) => {
    setSelectedTxId(txId);
    setWorkbenchDetailOpen(true);
    setActiveTab('workbench');
    setMobileMenuOpen(false);
  };

  const handleNavigate = (tab) => {
    setActiveTab(tab);
    if (tab === 'workbench') {
      setWorkbenchDetailOpen(false);
    }
    setMobileMenuOpen(false);
  };

  const handleGlobalSearchSubmit = (e) => {
    e.preventDefault();
    const q = globalSearch.trim().toLowerCase();
    if (!q) return;
    const match = transactions.find(
      (t) =>
        (t.transaction_id || '').toLowerCase().includes(q) ||
        (t.customer_id || '').toLowerCase().includes(q) ||
        (t.merchant_id || '').toLowerCase().includes(q)
    );
    if (match) {
      handleOpenTransaction(match.transaction_id);
      setGlobalSearch('');
      setWorkbenchSearch('');
    } else {
      setWorkbenchSearch(globalSearch.trim());
      setActiveTab('workbench');
      setWorkbenchDetailOpen(false);
    }
  };

  const canAccessManagerTabs = hasRole(currentUser?.role, UserRole.RISK_MANAGER);
  const isSystemReady = (readinessData?.status || '').toLowerCase() === 'ready';

  const initials = (currentUser?.display_name || currentUser?.username || 'RS')
    .split(' ')
    .map((p) => p[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  const navItems = [
    { id: 'overview', label: 'Overview', icon: Home, locked: false },
    { id: 'workbench', label: 'Investigation Workbench', icon: Search, locked: false },
    { id: 'risk-intel', label: 'Risk Intelligence', icon: BarChart2, locked: !canAccessManagerTabs },
    { id: 'copilot', label: 'RISOLVE Copilot', icon: Sparkles, locked: false },
    { id: 'audit', label: 'Audit Trail', icon: History, locked: false },
    { id: 'settings', label: 'Settings', icon: Settings, locked: false },
  ];

  const getConnPill = () => {
    if (connectionState === CONNECTION_STATES.CONNECTED)
      return { label: 'LIVE', dot: 'bg-emerald-500 animate-pulse', cls: 'text-emerald-700 bg-emerald-50 border-emerald-200' };
    if (connectionState === CONNECTION_STATES.CONNECTING || connectionState === CONNECTION_STATES.RECONNECTING)
      return { label: 'SYNCING', dot: 'bg-amber-500', cls: 'text-amber-700 bg-amber-50 border-amber-200' };
    return { label: 'DEGRADED', dot: 'bg-rose-500', cls: 'text-rose-700 bg-rose-50 border-rose-200' };
  };
  const connPill = getConnPill();

  return (
    <div className="min-h-screen bg-[#F4F8F6] text-[#0F2922] flex font-sans">
      <LiveNotificationToast />

      {/* Desktop Fixed Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 sticky top-0 h-screen">
        <Sidebar
          navItems={navItems}
          activeTab={activeTab}
          readinessData={readinessData}
          isSystemReady={isSystemReady}
          onNavigate={handleNavigate}
          onCloseMobile={() => setMobileMenuOpen(false)}
        />
      </aside>

      {/* Mobile / Tablet Slide-over Sidebar */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-[#0F2922]/40 backdrop-blur-xs" onClick={() => setMobileMenuOpen(false)} />
          <div className="relative w-64 max-w-[80vw] h-full z-10">
            <Sidebar
              navItems={navItems}
              activeTab={activeTab}
              readinessData={readinessData}
              isSystemReady={isSystemReady}
              onNavigate={handleNavigate}
              onCloseMobile={() => setMobileMenuOpen(false)}
            />
          </div>
        </div>
      )}

      {/* Main Column */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top White Header */}
        <header className="bg-white border-b border-[#E2ECE7] px-4 sm:px-6 py-3 sticky top-0 z-30 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3 flex-1 max-w-md">
            <button
              onClick={() => setMobileMenuOpen(true)}
              className="lg:hidden p-2 rounded-xl bg-[#F4F8F6] border border-[#E2ECE7] text-[#0F2922]"
              aria-label="Open menu"
            >
              <Menu className="w-4 h-4" />
            </button>

            <form onSubmit={handleGlobalSearchSubmit} className="relative flex-1">
              <Search className="w-4 h-4 absolute left-3 top-2.5 text-[#5A7168]" />
              <input
                type="text"
                value={globalSearch}
                onChange={(e) => setGlobalSearch(e.target.value)}
                placeholder="Search transactions, IDs..."
                className="w-full pl-9 pr-3 py-2 bg-[#F4F8F6] border border-[#E2ECE7] rounded-xl text-xs text-[#0F2922] placeholder-[#8CA39A] focus:outline-none focus:border-[#0D5C43]"
              />
            </form>
          </div>

          <div className="flex items-center gap-2.5 sm:gap-3">
            {/* Live SSE Pill */}
            <div className={`hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-[11px] font-bold ${connPill.cls}`}>
              <span className={`w-2 h-2 rounded-full ${connPill.dot}`} />
              <span>{connPill.label}</span>
            </div>

            {/* Notification Bell / Activity Drawer */}
            <LiveActivityCenter isOpen={activityDrawerOpen} onOpenChange={setActivityDrawerOpen} />

            {/* User Profile */}
            <div className="flex items-center gap-2.5 pl-2 border-l border-[#E2ECE7]">
              <div className="w-8 h-8 rounded-full bg-[#0D5C43] text-white text-xs font-bold flex items-center justify-center shrink-0">
                {initials}
              </div>
              <div className="hidden md:flex flex-col leading-tight">
                <span className="text-xs font-bold text-[#0F2922]">{currentUser?.display_name || 'Operator'}</span>
                <span className="text-[10px] text-[#5A7168]">{currentUser?.role?.replace(/_/g, ' ')}</span>
              </div>
              <button
                onClick={onLogout}
                title="Sign Out"
                aria-label="Sign Out"
                className="p-2 rounded-xl bg-[#F4F8F6] hover:bg-rose-50 border border-[#E2ECE7] hover:border-rose-200 text-[#5A7168] hover:text-rose-600 transition cursor-pointer"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          </div>
        </header>

        {/* Page Content */}
        <main className="flex-1 p-4 sm:p-6 lg:p-7 max-w-7xl w-full mx-auto">
          {loading && transactions.length === 0 ? (
            <div className="bg-white border border-[#E2ECE7] rounded-2xl p-12 flex flex-col items-center justify-center text-[#5A7168]">
              <div className="w-7 h-7 border-2 border-[#0D5C43] border-t-transparent rounded-full animate-spin mb-3" />
              <span className="text-xs font-medium">Loading RISOLVE workspace...</span>
            </div>
          ) : error && transactions.length === 0 ? (
            <div className="bg-white border border-rose-200 rounded-2xl p-8 text-center space-y-3">
              <AlertCircle className="w-8 h-8 text-rose-500 mx-auto" />
              <p className="text-sm font-bold text-[#0F2922]">Backend Connection Error</p>
              <p className="text-xs text-[#5A7168]">{error}</p>
              <button
                onClick={() => loadTransactions(false)}
                className="px-4 py-2 bg-[#0D5C43] text-white rounded-xl text-xs font-semibold cursor-pointer"
              >
                Retry
              </button>
            </div>
          ) : activeTab === 'overview' ? (
            <OverviewDashboard
              currentUser={currentUser}
              transactions={transactions}
              overviewMetrics={overviewMetrics}
              onOpenTransaction={handleOpenTransaction}
              onNavigate={handleNavigate}
              onOpenActivityDrawer={() => setActivityDrawerOpen(true)}
            />
          ) : activeTab === 'workbench' ? (
            workbenchDetailOpen && selectedTxId ? (
              <InvestigationPanel
                transactionId={selectedTxId}
                currentUser={currentUser}
                onClose={() => setWorkbenchDetailOpen(false)}
              />
            ) : (
              <TransactionList
                transactions={transactions}
                selectedTxId={selectedTxId}
                externalSearch={workbenchSearch}
                onSelect={(id) => {
                  setSelectedTxId(id);
                  setWorkbenchDetailOpen(true);
                }}
              />
            )
          ) : activeTab === 'risk-intel' ? (
            canAccessManagerTabs ? (
              <RiskIntelligenceConsole />
            ) : (
              <div className="bg-white border border-[#E2ECE7] rounded-2xl p-10 text-center space-y-2">
                <Lock className="w-8 h-8 text-amber-600 mx-auto" />
                <h2 className="text-base font-bold text-[#0F2922]">Manager Access Required</h2>
                <p className="text-xs text-[#5A7168]">
                  Portfolio Risk Intelligence and Risk Operations require the Risk Manager role or higher.
                </p>
              </div>
            )
          ) : activeTab === 'copilot' ? (
            <CopilotConsole
              transactions={transactions}
              selectedTxId={selectedTxId}
              onSelectTxId={setSelectedTxId}
              onOpenInWorkbench={handleOpenTransaction}
            />
          ) : activeTab === 'audit' ? (
            <AuditTrailConsole
              transactions={transactions}
              selectedTxId={selectedTxId}
              onSelectTxId={setSelectedTxId}
              onOpenInWorkbench={handleOpenTransaction}
            />
          ) : (
            <SettingsConsole
              currentUser={currentUser}
              healthStatus={healthStatus}
              readinessData={readinessData}
              onSelectDemoCase={handleOpenTransaction}
            />
          )}
        </main>
      </div>
    </div>
  );
}
