import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { User, Edit3, Save, Shield, Award, Calendar, Ticket } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useTrips } from '../context/TripContext';
import { api } from '../services/api';

export default function Profile() {
  const { user, setUser } = useAuth();
  const { trips, bookings, setActiveTripId } = useTrips();
  const [profileStats, setProfileStats] = useState(null);
  const [tab, setTab] = useState('personal');
  const [editing, setEditing] = useState(false);
  const [savedMsg, setSavedMsg] = useState('');

  const [personal, setPersonal] = useState({
    name: user?.name || '',
    phone: user?.phone || '',
    dob: user?.dob || '',
    gender: user?.gender || '',
    nationality: user?.nationality || 'Indian',
    preferred_language: user?.preferred_language || 'en',
  });

  const [prefs, setPrefs] = useState({
    preferred_destinations: (user?.preferences?.preferred_destinations || []).join(', '),
    budget_category: user?.preferences?.budget_category || 'Budget-Smart',
    preferred_transportation: user?.preferences?.preferred_transportation || 'flight',
    accommodation_preferences: user?.preferences?.accommodation_preferences || 'budget hotel',
    food_preferences: user?.preferences?.food_preferences || 'local',
    travel_interests: (user?.preferences?.travel_interests || ['culture', 'food']).join(', '),
    travel_companions: user?.preferences?.travel_companions || 'Friends / Family',
    accessibility_requirements: user?.preferences?.accessibility_requirements || 'None',
  });

  useEffect(() => {
    api.getProfile().then((res) => setProfileStats(res.stats)).catch(() => {});
  }, [trips]);

  const savePersonal = async (e) => {
    e.preventDefault();
    const updated = await api.updateProfile(personal);
    setUser(updated);
    setEditing(false);
    setSavedMsg('Personal information saved.');
  };

  const savePrefs = async (e) => {
    e.preventDefault();
    const updated = await api.updatePreferences({
      ...prefs,
      preferred_destinations: prefs.preferred_destinations.split(',').map((s) => s.trim()).filter(Boolean),
      travel_interests: prefs.travel_interests.split(',').map((s) => s.trim()).filter(Boolean),
    });
    setUser(updated);
    setSavedMsg('Travel preferences saved and linked to AI Trip Planner.');
  };

  const tripGroups = {
    upcoming: trips.filter((t) => t.status === 'upcoming'),
    ongoing: trips.filter((t) => t.status === 'ongoing'),
    completed: trips.filter((t) => t.status === 'completed'),
    cancelled: trips.filter((t) => t.status === 'cancelled'),
  };

  const historyBookings = bookings.filter((b) => ['Completed', 'Cancelled'].includes(b.status));

  return (
    <div className="space-y-6">
      {/* Swiggy/Zomato-style Profile Header */}
      <div className="rounded-2xl bg-gradient-to-r from-[#102A43] to-[#1A3B5C] text-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <div className="w-16 h-16 rounded-2xl bg-[#12B8A6] text-white text-2xl font-bold flex items-center justify-center shadow-md">
              {(user?.name || 'U').slice(0, 1).toUpperCase()}
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-2xl font-bold">{user?.name}</h1>
                <span className="px-2.5 py-0.5 rounded-full bg-[#12B8A6]/25 text-[#5EEAD4] text-xs font-semibold flex items-center gap-1">
                  <Award className="w-3.5 h-3.5" /> {user?.membership_status}
                </span>
              </div>
              <p className="text-sm text-slate-300">{user?.email} · {user?.phone}</p>
              <p className="text-xs text-slate-400 mt-0.5">ID: {user?.id} · Member since {user?.created_at?.slice(0, 10)}</p>
            </div>
          </div>
          <button
            onClick={() => { setTab('personal'); setEditing(true); }}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-white/10 hover:bg-white/20 text-sm font-semibold"
          >
            <Edit3 className="w-4 h-4" /> Edit Profile
          </button>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-6 pt-5 border-t border-white/10 text-center">
          <div><p className="text-2xl font-bold">{profileStats?.total_trips ?? trips.length}</p><p className="text-xs text-slate-300">Total Trips</p></div>
          <div><p className="text-2xl font-bold">{profileStats?.upcoming_trips ?? tripGroups.upcoming.length}</p><p className="text-xs text-slate-300">Upcoming</p></div>
          <div><p className="text-2xl font-bold">{profileStats?.completed_trips ?? tripGroups.completed.length}</p><p className="text-xs text-slate-300">Completed</p></div>
          <div><p className="text-2xl font-bold">₹{Math.round(profileStats?.total_expenditure_inr ?? 0).toLocaleString()}</p><p className="text-xs text-slate-300">Total Expenditure</p></div>
        </div>
      </div>

      {savedMsg && <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-900/30 border border-emerald-200 dark:border-emerald-700 text-sm text-emerald-700 dark:text-emerald-200">{savedMsg}</div>}

      {/* Section Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-slate-200 dark:border-slate-700 pb-3">
        {[
          ['personal', 'Personal Information'],
          ['preferences', 'Travel Preferences'],
          ['trips', 'My Trips'],
          ['history', 'Booking History'],
        ].map(([k, label]) => (
          <button
            key={k}
            onClick={() => setTab(k)}
            className={`px-4 py-2 rounded-xl text-sm font-semibold ${
              tab === k ? 'bg-[#12B8A6] text-white' : 'bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === 'personal' && (
        <form onSubmit={savePersonal} className="bg-white dark:bg-[#1F2937] rounded-2xl border border-slate-200 dark:border-slate-700 p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-lg flex items-center gap-2"><User className="w-5 h-5 text-[#12B8A6]" /> Personal Information</h2>
            {!editing && (
              <button type="button" onClick={() => setEditing(true)} className="text-xs font-semibold text-[#12B8A6] hover:underline">Edit</button>
            )}
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
            <div><label className="text-xs text-slate-500">Full Name</label><input disabled={!editing} value={personal.name} onChange={(e) => setPersonal({ ...personal, name: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-slate-50 dark:bg-slate-800 disabled:opacity-70" /></div>
            <div><label className="text-xs text-slate-500">Phone Number</label><input disabled={!editing} value={personal.phone} onChange={(e) => setPersonal({ ...personal, phone: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-slate-50 dark:bg-slate-800 disabled:opacity-70" /></div>
            <div><label className="text-xs text-slate-500">Date of Birth</label><input type="date" disabled={!editing} value={personal.dob} onChange={(e) => setPersonal({ ...personal, dob: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-slate-50 dark:bg-slate-800 disabled:opacity-70" /></div>
            <div><label className="text-xs text-slate-500">Gender</label><input disabled={!editing} value={personal.gender} onChange={(e) => setPersonal({ ...personal, gender: e.target.value })} placeholder="Optional" className="w-full mt-1 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-slate-50 dark:bg-slate-800 disabled:opacity-70" /></div>
            <div><label className="text-xs text-slate-500">Nationality</label><input disabled={!editing} value={personal.nationality} onChange={(e) => setPersonal({ ...personal, nationality: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-slate-50 dark:bg-slate-800 disabled:opacity-70" /></div>
            <div><label className="text-xs text-slate-500">Preferred Language</label>
              <select disabled={!editing} value={personal.preferred_language} onChange={(e) => setPersonal({ ...personal, preferred_language: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-slate-50 dark:bg-slate-800 disabled:opacity-70">
                <option value="en">English</option><option value="ta">Tamil</option><option value="hi">Hindi</option>
              </select>
            </div>
          </div>
          {editing && (
            <button type="submit" className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#12B8A6] text-white text-sm font-semibold">
              <Save className="w-4 h-4" /> Save Changes
            </button>
          )}
        </form>
      )}

      {tab === 'preferences' && (
        <form onSubmit={savePrefs} className="bg-white dark:bg-[#1F2937] rounded-2xl border border-slate-200 dark:border-slate-700 p-6 space-y-4 text-sm">
          <h2 className="font-bold text-lg">Travel Preferences (Used by AI Planner)</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div><label className="text-xs text-slate-500">Preferred Destinations (comma-separated)</label><input value={prefs.preferred_destinations} onChange={(e) => setPrefs({ ...prefs, preferred_destinations: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" /></div>
            <div><label className="text-xs text-slate-500">Budget Category</label><input value={prefs.budget_category} onChange={(e) => setPrefs({ ...prefs, budget_category: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" /></div>
            <div><label className="text-xs text-slate-500">Preferred Transportation</label><input value={prefs.preferred_transportation} onChange={(e) => setPrefs({ ...prefs, preferred_transportation: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" /></div>
            <div><label className="text-xs text-slate-500">Accommodation Preference</label><input value={prefs.accommodation_preferences} onChange={(e) => setPrefs({ ...prefs, accommodation_preferences: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" /></div>
            <div><label className="text-xs text-slate-500">Food Preferences</label><input value={prefs.food_preferences} onChange={(e) => setPrefs({ ...prefs, food_preferences: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" /></div>
            <div><label className="text-xs text-slate-500">Travel Interests (comma-separated)</label><input value={prefs.travel_interests} onChange={(e) => setPrefs({ ...prefs, travel_interests: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" /></div>
            <div><label className="text-xs text-slate-500">Travel Companions</label><input value={prefs.travel_companions} onChange={(e) => setPrefs({ ...prefs, travel_companions: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" /></div>
            <div><label className="text-xs text-slate-500">Accessibility Requirements</label><input value={prefs.accessibility_requirements} onChange={(e) => setPrefs({ ...prefs, accessibility_requirements: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" /></div>
          </div>
          <button type="submit" className="px-5 py-2.5 rounded-xl bg-[#12B8A6] text-white font-semibold">Save Preferences</button>
        </form>
      )}

      {tab === 'trips' && (
        <div className="space-y-6">
          {Object.entries(tripGroups).map(([statusKey, list]) => (
            <div key={statusKey} className="space-y-2.5">
              <h3 className="font-bold capitalize text-sm text-slate-500">{statusKey} Trips ({list.length})</h3>
              {list.length === 0 ? (
                <p className="text-xs text-slate-400">No {statusKey} trips.</p>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {list.map((t) => (
                    <div key={t.id} className="p-4 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 flex items-center justify-between gap-3">
                      <div>
                        <p className="font-bold">{t.origin} → {t.destination}</p>
                        <p className="text-xs text-slate-500">{t.start_date} to {t.end_date} · {t.travellers} pax · ₹{Math.round(t.budget).toLocaleString()}</p>
                        <span className="inline-block mt-1 px-2 py-0.5 rounded bg-teal-50 dark:bg-teal-900/30 text-[#12B8A6] text-[10px] font-semibold uppercase">{t.status}</span>
                      </div>
                      <Link
                        to="/itinerary"
                        onClick={() => setActiveTripId(t.id)}
                        className="px-3 py-1.5 rounded-xl bg-[#12B8A6] text-white text-xs font-semibold"
                      >
                        View Trip
                      </Link>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {tab === 'history' && (
        <div className="bg-white dark:bg-[#1F2937] rounded-2xl border border-slate-200 dark:border-slate-700 p-6 space-y-3">
          <h2 className="font-bold text-lg flex items-center gap-2"><Ticket className="w-5 h-5 text-[#12B8A6]" /> Booking History (Completed & Cancelled)</h2>
          {historyBookings.length === 0 ? (
            <p className="text-sm text-slate-500">No completed or cancelled bookings yet.</p>
          ) : (
            historyBookings.map((b) => (
              <div key={b.id} className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 flex items-center justify-between text-sm">
                <div>
                  <p className="font-bold">{b.reference} · {b.title} ({b.booking_type})</p>
                  <p className="text-xs text-slate-500">{b.provider} · {b.booking_date} · Status: {b.status}</p>
                </div>
                <span className="font-bold">₹{Math.round(b.amount).toLocaleString()}</span>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}

