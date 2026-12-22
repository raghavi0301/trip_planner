import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Loader2, Sparkles } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useTrips } from '../context/TripContext';
import { api } from '../services/api';

const PREFS = ['culture', 'food', 'nature', 'adventure', 'shopping', 'relaxation', 'family', 'budget'];

export default function TripPlanner() {
  const { user } = useAuth();
  const { refreshAll, setActiveTripId } = useTrips();
  const navigate = useNavigate();

  const today = new Date();
  const depDef = new Date(today.getTime() + 4 * 86400000).toISOString().slice(0, 10);
  const retDef = new Date(today.getTime() + 6 * 86400000).toISOString().slice(0, 10);

  const [form, setForm] = useState({
    origin: 'Chennai',
    destination: user?.preferences?.preferred_destinations?.[0] || 'Singapore',
    start_date: depDef,
    end_date: retDef,
    budget: 30000,
    travellers: 1,
    preferences: user?.preferences?.travel_interests || ['culture', 'food'],
    preferred_transport: user?.preferences?.preferred_transportation || 'flight',
    accommodation_preference: user?.preferences?.accommodation_preferences || 'budget hotel',
    special_requirements: '',
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const togglePref = (p) => {
    setForm((prev) => ({
      ...prev,
      preferences: prev.preferences.includes(p) ? prev.preferences.filter((x) => x !== p) : [...prev.preferences, p],
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const trip = await api.createTrip({
        ...form,
        budget: Number(form.budget),
        travellers: Number(form.travellers),
      });
      await refreshAll();
      setActiveTripId(trip.id);
      navigate('/itinerary');
    } catch (err) {
      setError(err.message || 'Failed to plan trip');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">AI Trip Planner</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">Pre-filled with your saved profile preferences.</p>
        </div>
        <div className="flex gap-2">
          <button type="button" onClick={() => setForm({ ...form, origin: 'Chennai', destination: 'Singapore', budget: 30000 })} className="px-3 py-1.5 rounded-xl text-xs font-semibold bg-[#12B8A6]/15 text-[#0F9B8E] dark:text-[#12B8A6]">
            Singapore · ₹30,000
          </button>
          <button type="button" onClick={() => setForm({ ...form, origin: 'Bengaluru', destination: 'Goa', budget: 15000 })} className="px-3 py-1.5 rounded-xl text-xs font-semibold bg-amber-100 dark:bg-amber-900/30 text-amber-800 dark:text-amber-300">
            Goa · ₹15,000
          </button>
        </div>
      </div>

      {error && <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-900/30 text-rose-700 dark:text-rose-200 text-sm">{error}</div>}

      <form onSubmit={handleSubmit} className="p-6 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
          <div><label className="text-xs font-semibold text-slate-500">Origin</label><input required value={form.origin} onChange={(e) => setForm({ ...form, origin: e.target.value })} className="w-full mt-1 px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" /></div>
          <div><label className="text-xs font-semibold text-slate-500">Destination</label><input required value={form.destination} onChange={(e) => setForm({ ...form, destination: e.target.value })} className="w-full mt-1 px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" /></div>
          <div><label className="text-xs font-semibold text-slate-500">Departure Date</label><input type="date" required value={form.start_date} onChange={(e) => setForm({ ...form, start_date: e.target.value })} className="w-full mt-1 px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" /></div>
          <div><label className="text-xs font-semibold text-slate-500">Return Date</label><input type="date" required value={form.end_date} onChange={(e) => setForm({ ...form, end_date: e.target.value })} className="w-full mt-1 px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" /></div>
          <div><label className="text-xs font-semibold text-slate-500">Total Budget (INR ₹)</label><input type="number" min={1000} required value={form.budget} onChange={(e) => setForm({ ...form, budget: e.target.value })} className="w-full mt-1 px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" /></div>
          <div><label className="text-xs font-semibold text-slate-500">Number of Travellers</label><input type="number" min={1} max={20} required value={form.travellers} onChange={(e) => setForm({ ...form, travellers: e.target.value })} className="w-full mt-1 px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" /></div>
          <div><label className="text-xs font-semibold text-slate-500">Transportation</label>
            <select value={form.preferred_transport} onChange={(e) => setForm({ ...form, preferred_transport: e.target.value })} className="w-full mt-1 px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800">
              <option value="flight">Flight</option><option value="train">Train</option><option value="bus">Bus</option><option value="car">Car</option>
            </select>
          </div>
          <div><label className="text-xs font-semibold text-slate-500">Accommodation</label>
            <select value={form.accommodation_preference} onChange={(e) => setForm({ ...form, accommodation_preference: e.target.value })} className="w-full mt-1 px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800">
              <option value="hostel">Hostel</option><option value="budget hotel">Budget Hotel</option><option value="mid-range">Mid-Range</option><option value="resort">Resort</option>
            </select>
          </div>
        </div>

        <div>
          <label className="text-xs font-semibold text-slate-500">Special Requirements</label>
          <input value={form.special_requirements} onChange={(e) => setForm({ ...form, special_requirements: e.target.value })} placeholder="e.g. Vegetarian food, wheelchair access, kid-friendly" className="w-full mt-1 px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-sm" />
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-500 mb-2">Travel Interests</label>
          <div className="flex flex-wrap gap-2">
            {PREFS.map((p) => (
              <button type="button" key={p} onClick={() => togglePref(p)} className={`px-3 py-1.5 rounded-full text-xs font-semibold capitalize border ${form.preferences.includes(p) ? 'bg-[#12B8A6] text-white border-[#12B8A6]' : 'border-slate-300 dark:border-slate-600'}`}>
                {p}
              </button>
            ))}
          </div>
        </div>

        <button type="submit" disabled={loading} className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-[#12B8A6] hover:bg-[#0F9B8E] text-white font-semibold text-sm disabled:opacity-60">
          {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
          {loading ? 'Generating AI Trip...' : 'Generate Trip Plan'}
        </button>
      </form>
    </div>
  );
}

