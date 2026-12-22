import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Compass, Eye, EyeOff, Loader2, Lock, Mail } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPw, setShowPw] = useState(false);
  const [rememberMe, setRememberMe] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Forgot password modal state
  const [forgotOpen, setForgotOpen] = useState(false);
  const [resetEmail, setResetEmail] = useState('');
  const [resetToken, setResetToken] = useState('');
  const [demoTokenHint, setDemoTokenHint] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [resetMsg, setResetMsg] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (!email.trim() || !password) {
      setError('Please enter both email and password.');
      return;
    }
    setLoading(true);
    try {
      await login(email.trim(), password, rememberMe);
      navigate('/dashboard');
    } catch (err) {
      setError(err.message || 'Invalid credentials');
    } finally {
      setLoading(false);
    }
  };

  const fillDemo = () => {
    setEmail('demo@travelmate.ai');
    setPassword('Demo@1234');
  };

  const handleRequestReset = async (e) => {
    e.preventDefault();
    setResetMsg('');
    try {
      const res = await api.forgotPassword(resetEmail);
      setDemoTokenHint(res.demo_reset_token);
      setResetMsg(`${res.mode}: ${res.message}`);
    } catch (err) {
      setResetMsg(err.message);
    }
  };

  const handleConfirmReset = async (e) => {
    e.preventDefault();
    try {
      await api.resetPassword({ email: resetEmail, reset_token: resetToken, new_password: newPassword });
      setResetMsg('Password updated! You can now log in.');
      setTimeout(() => setForgotOpen(false), 1200);
    } catch (err) {
      setResetMsg(err.message);
    }
  };

  return (
    <div className="min-h-screen grid grid-cols-1 lg:grid-cols-2 bg-[#F5F8FA] dark:bg-[#101827] text-[#102A43] dark:text-slate-100">
      {/* Left Travel Visual */}
      <div className="hidden lg:block relative overflow-hidden">
        <img
          src="https://images.unsplash.com/photo-1488085061387-422e29b40080?auto=format&fit=crop&w=1400&q=80"
          alt="Travel background"
          className="w-full h-full object-cover"
        />
        <div className="absolute inset-0 bg-gradient-to-br from-[#102A43]/85 via-[#102A43]/60 to-[#12B8A6]/40" />
        <div className="absolute inset-0 p-12 flex flex-col justify-between text-white">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="w-10 h-10 rounded-xl bg-[#12B8A6] flex items-center justify-center">
              <Compass className="w-6 h-6" />
            </div>
            <span className="font-bold text-xl tracking-tight">SoonaPaana AI</span>
          </Link>
          <div>
            <h2 className="text-3xl font-extrabold leading-snug">Your personal AI travel planner, budget guardian & local guide.</h2>
            <p className="mt-3 text-slate-200 text-sm max-w-md">
              Sign in to access your trips, live maps, upcoming bookings, expense charts, and multilingual voice assistant.
            </p>
          </div>
        </div>
      </div>

      {/* Right Form */}
      <div className="flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md bg-white dark:bg-[#1F2937] rounded-2xl border border-slate-200 dark:border-slate-700 shadow-sm p-7 space-y-5">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold">Welcome back</h1>
              <p className="text-sm text-slate-500 dark:text-slate-400">Sign in to your SoonaPaana AI account</p>
            </div>
            <button
              type="button"
              onClick={fillDemo}
              className="px-2.5 py-1 rounded-lg bg-[#12B8A6]/15 text-[#0F9B8E] dark:text-[#12B8A6] text-xs font-semibold hover:bg-[#12B8A6]/25"
            >
              Fill Demo
            </button>
          </div>

          {error && (
            <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-900/30 border border-rose-200 dark:border-rose-700 text-sm text-rose-700 dark:text-rose-300">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1">Email</label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-sm focus:ring-2 focus:ring-[#12B8A6] focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1">Password</label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type={showPw ? 'text' : 'password'}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full pl-10 pr-10 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-sm focus:ring-2 focus:ring-[#12B8A6] focus:outline-none"
                />
                <button
                  type="button"
                  onClick={() => setShowPw(!showPw)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                  aria-label="Toggle password visibility"
                >
                  {showPw ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <div className="flex items-center justify-between text-xs">
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" checked={rememberMe} onChange={(e) => setRememberMe(e.target.checked)} className="accent-[#12B8A6]" />
                Remember me
              </label>
              <button type="button" onClick={() => setForgotOpen(true)} className="text-[#12B8A6] font-semibold hover:underline">
                Forgot password?
              </button>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 rounded-xl bg-[#12B8A6] hover:bg-[#0F9B8E] text-white font-semibold text-sm flex items-center justify-center gap-2 disabled:opacity-60"
            >
              {loading && <Loader2 className="w-4 h-4 animate-spin" />}
              {loading ? 'Signing in...' : 'Login'}
            </button>
          </form>

          <button
            type="button"
            disabled
            title="Google OAuth requires Firebase Web SDK client configuration"
            className="w-full py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-medium text-slate-400 cursor-not-allowed"
          >
            Continue with Google (Configure Firebase OAuth to enable)
          </button>

          <p className="text-center text-sm text-slate-600 dark:text-slate-400">
            New to SoonaPaana AI?{' '}
            <Link to="/register" className="text-[#12B8A6] font-semibold hover:underline">
              Create an account
            </Link>
          </p>
        </div>
      </div>

      {/* Forgot Password Demo Modal */}
      {forgotOpen && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="w-full max-w-md bg-white dark:bg-[#1F2937] rounded-2xl p-6 space-y-4 border border-slate-200 dark:border-slate-700">
            <h2 className="font-bold text-lg">Reset Password (Demo Mode)</h2>
            <p className="text-xs text-slate-500">Email service is not configured, so a demo reset code is shown directly.</p>
            {resetMsg && <p className="text-xs p-2.5 rounded-lg bg-teal-50 dark:bg-teal-900/30 text-teal-800 dark:text-teal-200">{resetMsg}</p>}
            {demoTokenHint && <p className="text-xs font-mono bg-slate-100 dark:bg-slate-800 p-2 rounded">Demo Code: <strong>{demoTokenHint}</strong></p>}

            <form onSubmit={handleRequestReset} className="flex gap-2">
              <input type="email" required value={resetEmail} onChange={(e) => setResetEmail(e.target.value)} placeholder="Account email" className="flex-1 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-sm" />
              <button type="submit" className="px-3 py-2 rounded-xl bg-[#102A43] text-white text-xs font-semibold">Get Code</button>
            </form>

            {demoTokenHint && (
              <form onSubmit={handleConfirmReset} className="space-y-2.5 pt-2 border-t border-slate-200 dark:border-slate-700">
                <input type="text" required value={resetToken} onChange={(e) => setResetToken(e.target.value)} placeholder="Enter demo code" className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-sm" />
                <input type="password" required minLength={6} value={newPassword} onChange={(e) => setNewPassword(e.target.value)} placeholder="New password (min 6 chars)" className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-sm" />
                <button type="submit" className="w-full py-2 rounded-xl bg-[#12B8A6] text-white text-sm font-semibold">Reset Password</button>
              </form>
            )}
            <button onClick={() => setForgotOpen(false)} className="w-full py-2 text-xs text-slate-500 hover:underline">Close</button>
          </div>
        </div>
      )}
    </div>
  );
}

