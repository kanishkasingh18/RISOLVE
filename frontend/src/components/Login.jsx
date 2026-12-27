import React, { useState, useEffect } from 'react';
import { ShieldCheck, Eye, EyeOff, Lock, ArrowRight, AlertCircle } from 'lucide-react';
import { loginUser } from '../api/auth';
import { fetchHealthStatus } from '../api/api';

const DEMO_ROLES = [
  { label: 'Risk Analyst', username: 'analyst', desc: 'Investigate & decide' },
  { label: 'Risk Manager', username: 'manager', desc: 'Intelligence & Ops' },
  { label: 'Risk Admin', username: 'admin', desc: 'Full + Simulator' },
  { label: 'Read Only', username: 'viewer', desc: 'Observer access' },
];

export function Login({ onLoginSuccess }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);
  const [authMode, setAuthMode] = useState('production');

  useEffect(() => {
    fetchHealthStatus()
      .then((health) => {
        if (health?.auth_mode) {
          setAuthMode(health.auth_mode.toLowerCase());
        }
      })
      .catch(() => {
        setAuthMode('production');
      });
  }, []);

  const handleSubmit = async (e) => {
    if (e) e.preventDefault();
    if (!username.trim() || !password) {
      setError('Please enter both username and password.');
      return;
    }

    setError(null);
    setLoading(true);
    try {
      const data = await loginUser(username.trim(), password);
      onLoginSuccess(data.user);
    } catch (err) {
      setError(err.message || 'Authentication failed. Check your credentials.');
    } finally {
      setLoading(false);
    }
  };

  const handleSelectDemoUsername = (preset) => {
    setUsername(preset.username);
    setPassword('');
    setError(null);
  };

  return (
    <div className="min-h-screen bg-[#F4F8F6] flex items-center justify-center p-4 sm:p-6">
      <div className="w-full max-w-4xl bg-white rounded-3xl border border-[#E2ECE7] shadow-xl overflow-hidden grid grid-cols-1 md:grid-cols-12">
        {/* Left Emerald Brand Panel */}
        <div className="md:col-span-5 bg-gradient-to-br from-[#0A3B2C] via-[#0B4635] to-[#06281E] text-white p-8 sm:p-10 flex flex-col justify-between relative overflow-hidden">
          <div className="relative z-10">
            <div className="flex items-center gap-2.5 mb-8">
              <div className="w-9 h-9 rounded-xl bg-emerald-500/20 border border-emerald-400/30 flex items-center justify-center text-emerald-300 font-black text-lg">
                R
              </div>
              <span className="text-xl font-extrabold tracking-tight">RISOLVE</span>
            </div>

            <h1 className="text-2xl sm:text-3xl font-bold leading-snug tracking-tight">
              Smarter transaction monitoring. Clearer risk decisions.
            </h1>
            <p className="text-sm text-emerald-100/80 mt-3 leading-relaxed">
              Context-aware payment risk resolution combining ML signals, customer trust context, and human oversight.
            </p>
          </div>

          {/* Decorative Shield Graphic */}
          <div className="relative z-10 mt-10 flex items-center justify-center">
            <div className="w-36 h-36 rounded-3xl bg-emerald-400/10 border border-emerald-400/20 flex items-center justify-center shadow-inner">
              <ShieldCheck className="w-16 h-16 text-emerald-300 stroke-[1.5]" />
            </div>
          </div>

          <div className="relative z-10 mt-8 pt-4 border-t border-white/10 flex items-center justify-between text-[11px] text-emerald-200/80">
            <span>Role-Based Access Control</span>
            {(authMode === 'demo' || authMode === 'public_demo') && (
              <span className="px-2 py-0.5 rounded-full bg-emerald-400/20 text-emerald-200 font-semibold">
                {authMode === 'public_demo' ? 'Public Demo' : 'Demo Mode'}
              </span>
            )}
          </div>
        </div>

        {/* Right Sign-In Form */}
        <div className="md:col-span-7 p-8 sm:p-12 flex flex-col justify-center">
          <div className="mb-7">
            <h2 className="text-2xl font-bold text-[#0F2922]">Welcome Back</h2>
            <p className="text-sm text-[#5A7168] mt-1">Sign in to your RISOLVE operator account</p>
          </div>

          {error && (
            <div className="mb-5 p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs flex items-start gap-2.5">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-[#0F2922] mb-1.5">
                Username
              </label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="Enter your operator username"
                className="w-full bg-[#F8FBFA] border border-[#D4E3DC] rounded-xl px-3.5 py-2.5 text-sm text-[#0F2922] placeholder-[#8CA39A] focus:outline-none focus:border-[#0D5C43] focus:ring-2 focus:ring-[#0D5C43]/15 transition"
                disabled={loading}
                required
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-[#0F2922] mb-1.5">
                Password
              </label>
              <div className="relative">
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
                  className="w-full bg-[#F8FBFA] border border-[#D4E3DC] rounded-xl px-3.5 py-2.5 pr-10 text-sm text-[#0F2922] placeholder-[#8CA39A] focus:outline-none focus:border-[#0D5C43] focus:ring-2 focus:ring-[#0D5C43]/15 transition"
                  disabled={loading}
                  required
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  className="absolute right-3 top-2.5 text-[#5A7168] hover:text-[#0F2922] p-0.5 cursor-pointer"
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full mt-2 bg-[#0D5C43] hover:bg-[#0A4A36] active:bg-[#083B2B] disabled:opacity-60 text-white font-semibold py-2.5 px-4 rounded-xl text-sm transition flex items-center justify-center gap-2 shadow-sm cursor-pointer"
            >
              {loading ? (
                <>
                  <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  <span>Signing in...</span>
                </>
              ) : (
                <>
                  <span>Login</span>
                  <ArrowRight className="w-4 h-4" />
                </>
              )}
            </button>
          </form>

          {(authMode === 'demo' || authMode === 'public_demo') && (
            <div className="mt-7 pt-5 border-t border-[#E2ECE7]">
              <div className="flex items-center justify-between text-xs text-[#5A7168] mb-2.5">
                <span className="font-semibold flex items-center gap-1.5">
                  <Lock className="w-3.5 h-3.5 text-[#0D5C43]" /> Demo Mode Role Prefill
                </span>
                <span className="text-[11px]">Enter password to sign in</span>
              </div>
              <div className="grid grid-cols-2 gap-2">
                {DEMO_ROLES.filter((preset) => !(authMode === 'public_demo' && preset.username === 'admin')).map((preset) => (
                  <button
                    key={preset.username}
                    type="button"
                    onClick={() => handleSelectDemoUsername(preset)}
                    disabled={loading}
                    className="p-2.5 rounded-xl bg-[#F4F8F6] hover:bg-[#E7F1EC] border border-[#E2ECE7] text-left transition cursor-pointer"
                  >
                    <div className="text-xs font-semibold text-[#0F2922]">{preset.label}</div>
                    <div className="text-[11px] text-[#5A7168]">{preset.desc}</div>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
