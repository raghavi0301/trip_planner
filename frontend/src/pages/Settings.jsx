import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Settings as SettingsIcon, Lock, Bell, Shield, LogOut } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { api } from '../services/api';

export default function Settings() {
  const { user, setUser, logout } = useAuth();
  const { theme, setTheme } = useTheme();
  const navigate = useNavigate();

  const [pwForm, setPwForm] = useState({ current_password: '', new_password: '' });
  const [notifPrefs, setNotifPrefs] = useState(user?.notification_prefs || { weather: true, budget: true, bookings: true });
  const [privacyPrefs, setPrivacyPrefs] = useState(user?.privacy_prefs || { profile_visible: false, share_analytics: true });
  const [msg, setMsg] = useState('');

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    try {
      await api.changePassword(pwForm);
      setPwForm({ current_password: '', new_password: '' });
      setMsg('Password changed successfully.');
    } catch (err) {
      setMsg(err.message);
    }
  };

  const saveSettings = async () => {
    const updated = await api.updateProfile({
      theme,
      notification_prefs: notifPrefs,
      privacy_prefs: privacyPrefs,
    });
    setUser(updated);
    setMsg('Account settings saved.');
  };

  return (
    <div className="max-w-3xl space-y-6">
      <h1 className="text-2xl font-bold flex items-center gap-2">
        <SettingsIcon className="w-6 h-6 text-[#12B8A6]" /> Account Settings
      </h1>

      {msg && <div className="p-3 rounded-xl bg-teal-50 dark:bg-teal-900/30 border border-teal-200 dark:border-teal-700 text-sm">{msg}</div>}

      <div className="p-6 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 space-y-3">
        <h2 className="font-bold">Theme Preference</h2>
        <div className="flex gap-3">
          {['light', 'dark'].map((t) => (
            <button
              key={t}
              onClick={() => setTheme(t)}
              className={`px-4 py-2 rounded-xl text-sm font-semibold capitalize border ${
                theme === t ? 'bg-[#12B8A6] text-white border-[#12B8A6]' : 'border-slate-300 dark:border-slate-600'
              }`}
            >
              {t} Mode
            </button>
          ))}
        </div>
      </div>

      <div className="p-6 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 space-y-3">
        <h2 className="font-bold flex items-center gap-2"><Bell className="w-4 h-4 text-[#12B8A6]" /> Notification Preferences</h2>
        {['weather', 'budget', 'bookings'].map((k) => (
          <label key={k} className="flex items-center justify-between text-sm capitalize cursor-pointer">
            <span>{k} alerts & reminders</span>
            <input type="checkbox" checked={Boolean(notifPrefs[k])} onChange={(e) => setNotifPrefs({ ...notifPrefs, [k]: e.target.checked })} className="accent-[#12B8A6]" />
          </label>
        ))}
        <p className="text-xs text-slate-500">Push notifications (FCM): Unavailable without Firebase client config; in-app centre is active.</p>
        <button onClick={saveSettings} className="px-4 py-2 rounded-xl bg-[#12B8A6] text-white text-xs font-semibold">Save Preferences</button>
      </div>

      <div className="p-6 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 space-y-3">
        <h2 className="font-bold flex items-center gap-2"><Shield className="w-4 h-4 text-[#12B8A6]" /> Privacy</h2>
        <label className="flex items-center justify-between text-sm cursor-pointer">
          <span>Allow anonymous travel analytics</span>
          <input type="checkbox" checked={Boolean(privacyPrefs.share_analytics)} onChange={(e) => setPrivacyPrefs({ ...privacyPrefs, share_analytics: e.target.checked })} className="accent-[#12B8A6]" />
        </label>
      </div>

      <form onSubmit={handlePasswordChange} className="p-6 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 space-y-3">
        <h2 className="font-bold flex items-center gap-2"><Lock className="w-4 h-4 text-[#12B8A6]" /> Change Password</h2>
        <input type="password" required placeholder="Current password" value={pwForm.current_password} onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })} className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-sm" />
        <input type="password" required minLength={6} placeholder="New password (min 6 chars)" value={pwForm.new_password} onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })} className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-sm" />
        <button type="submit" className="px-4 py-2 rounded-xl bg-[#102A43] text-white text-xs font-semibold">Update Password</button>
      </form>

      <button
        onClick={async () => { await logout(); navigate('/login'); }}
        className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-sm font-semibold"
      >
        <LogOut className="w-4 h-4" /> Logout
      </button>
    </div>
  );
}

