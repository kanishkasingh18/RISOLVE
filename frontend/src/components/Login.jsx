import React, { useState } from 'react';
import { loginUser } from '../api/auth';

const DEMO_PRESETS = [
  { label: 'Risk Analyst', username: 'analyst', password: 'analyst123', role: 'RISK_ANALYST', desc: 'Investigate cases & submit decisions' },
  { label: 'Risk Manager', username: 'manager', password: 'manager123', role: 'RISK_MANAGER', desc: 'Analytics & Risk Intelligence access' },
  { label: 'Risk Admin', username: 'admin', password: 'admin123', role: 'RISK_ADMIN', desc: 'Full access + Demo Simulator controls' },
  { label: 'Read Only', username: 'viewer', password: 'viewer123', role: 'READ_ONLY', desc: 'Observer access, no decision authority' },
];

export function Login({ onLoginSuccess }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    if (e) e.preventDefault();
    if (!username || !password) {
      setError('Please provide both username and password.');
      return;
    }

    setError(null);
    setLoading(true);

    try {
      const data = await loginUser(username, password);
      setLoading(false);
      onLoginSuccess(data.user);
    } catch (err) {
      setLoading(false);
      setError(err.message || 'Login failed. Please check your credentials.');
    }
  };

  const handleQuickLogin = (preset) => {
    setUsername(preset.username);
    setPassword(preset.password);
    setError(null);
    setLoading(true);
    loginUser(preset.username, preset.password)
      .then((data) => {
        setLoading(false);
        onLoginSuccess(data.user);
      })
      .catch((err) => {
        setLoading(false);
        setError(err.message || 'Quick login failed');
      });
  };

  return (
    <div className="min-h-screen bg-[#0d1117] text-[#e6edf3] flex flex-col justify-center items-center px-4 py-12">
      {/* Brand Header */}
      <div className="text-center mb-8">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#1f2937] border border-[#374151] text-xs font-mono text-cyan-400 mb-4">
          <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
          DEMO AUTHENTICATION ACTIVE
        </div>
        <h1 className="text-3xl font-bold tracking-tight text-white flex items-center justify-center gap-2">
          <span className="text-blue-500 font-mono">RISOLVE</span>
          <span className="text-xs px-2 py-0.5 rounded bg-blue-900/60 text-blue-300 font-mono border border-blue-700/50">SECURE SHELL</span>
        </h1>
        <p className="text-sm text-slate-400 mt-2 max-w-sm">
          Context-Aware Payment Risk Resolution Platform — Internal Access Control
        </p>
      </div>

      {/* Login Card */}
      <div className="w-full max-w-md bg-[#161b22] border border-[#30363d] rounded-xl p-8 shadow-2xl">
        <div className="border-b border-[#30363d] pb-4 mb-6">
          <h2 className="text-lg font-semibold text-white">Operator Sign In</h2>
          <p className="text-xs text-slate-400">Authenticate with internal user role credentials</p>
        </div>

        {error && (
          <div className="mb-6 p-3 rounded-lg bg-red-950/60 border border-red-800/60 text-red-300 text-xs font-mono flex items-start gap-2">
            <span>⚠</span>
            <div>{error}</div>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1 font-mono uppercase tracking-wider">
              Username
            </label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="e.g. analyst"
              className="w-full bg-[#0d1117] border border-[#30363d] rounded-lg px-3 py-2 text-sm text-slate-100 placeholder-slate-600 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 font-mono transition-colors"
              disabled={loading}
              required
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1 font-mono uppercase tracking-wider">
              Password
            </label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full bg-[#0d1117] border border-[#30363d] rounded-lg px-3 py-2 text-sm text-slate-100 placeholder-slate-600 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 font-mono transition-colors"
              disabled={loading}
              required
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full mt-2 bg-blue-600 hover:bg-blue-500 active:bg-blue-700 text-white font-medium py-2.5 px-4 rounded-lg text-sm transition-colors flex items-center justify-center gap-2 shadow-lg shadow-blue-900/30 font-mono"
          >
            {loading ? (
              <>
                <span className="w-4 h-4 border-2 border-white/20 border-t-white rounded-full animate-spin"></span>
                <span>Authenticating...</span>
              </>
            ) : (
              <span>Sign In to RISOLVE</span>
            )}
          </button>
        </form>

        {/* Quick Demo Selectors */}
        <div className="mt-8 pt-6 border-t border-[#30363d]">
          <div className="text-xs font-mono text-slate-400 mb-3 flex items-center justify-between">
            <span>QUICK DEMO ROLES</span>
            <span className="text-[10px] text-cyan-400/80">1-CLICK TEST DRIVE</span>
          </div>

          <div className="grid grid-cols-2 gap-2">
            {DEMO_PRESETS.map((preset) => (
              <button
                key={preset.username}
                type="button"
                onClick={() => handleQuickLogin(preset)}
                disabled={loading}
                className="p-2.5 rounded-lg bg-[#0d1117] hover:bg-[#1f2937] border border-[#30363d] hover:border-slate-600 text-left transition-all group"
              >
                <div className="text-xs font-medium text-slate-200 group-hover:text-blue-400 font-mono flex items-center justify-between">
                  <span>{preset.label}</span>
                  <span className="text-[10px] text-slate-500 font-mono">→</span>
                </div>
                <div className="text-[10px] text-slate-500 mt-0.5 line-clamp-1">
                  {preset.desc}
                </div>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Footer Info */}
      <div className="mt-8 text-center text-xs text-slate-500 font-mono">
        RISOLVE AI Risk Operations Platform • Phase 14 Security Hardened Shell
      </div>
    </div>
  );
}
