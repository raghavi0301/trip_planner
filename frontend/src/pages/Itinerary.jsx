import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Clock, Navigation, Trash2, ArrowUp, ArrowDown, CloudRain, Compass, MapPin, Plus } from 'lucide-react';
import { useTrips } from '../context/TripContext';
import { api } from '../services/api';
import DataBadge from '../components/DataBadge';

const GENERIC_BEACH = 'photo-1507525428034-b723cf961d3e';

function getLocationImage(item, destination = '') {
  if (item.image_url && !item.image_url.includes(GENERIC_BEACH)) {
    return item.image_url;
  }
  const text = `${item.activity} ${item.location} ${destination}`.toLowerCase();
  const pairs = [
    ['merlion', 'https://images.unsplash.com/photo-1525625293386-3f8f99389edd?auto=format&fit=crop&w=800&q=80'],
    ['marina bay', 'https://images.unsplash.com/photo-1525625293386-3f8f99389edd?auto=format&fit=crop&w=800&q=80'],
    ['chinatown', 'https://images.unsplash.com/photo-1565967511849-76a60a516170?auto=format&fit=crop&w=800&q=80'],
    ['gardens by the bay', 'https://images.unsplash.com/photo-1508964942454-1a56651d54ac?auto=format&fit=crop&w=800&q=80'],
    ['supertree', 'https://images.unsplash.com/photo-1508964942454-1a56651d54ac?auto=format&fit=crop&w=800&q=80'],
    ['little india', 'https://images.unsplash.com/photo-1574227492706-f65b24c3688a?auto=format&fit=crop&w=800&q=80'],
    ['artscience', 'https://images.unsplash.com/photo-1555217851-6141535bd771?auto=format&fit=crop&w=800&q=80'],
    ['changi', 'https://images.unsplash.com/photo-1583248369069-9d91f1640fe6?auto=format&fit=crop&w=800&q=80'],
    ['amber fort', 'https://images.unsplash.com/photo-1599661046289-e31897846e41?auto=format&fit=crop&w=800&q=80'],
    ['hawa mahal', 'https://images.unsplash.com/photo-1477587458883-47145ed94245?auto=format&fit=crop&w=800&q=80'],
    ['city palace', 'https://images.unsplash.com/photo-1603262110263-fb0112e7cc33?auto=format&fit=crop&w=800&q=80'],
    ['jaipur', 'https://images.unsplash.com/photo-1477587458883-47145ed94245?auto=format&fit=crop&w=800&q=80'],
    ['aguada', 'https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?auto=format&fit=crop&w=800&q=80'],
    ['bom jesus', 'https://images.unsplash.com/photo-1587922546307-776227941871?auto=format&fit=crop&w=800&q=80'],
    ['baga', 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=800&q=80'],
    ['goa', 'https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?auto=format&fit=crop&w=800&q=80'],
    ['ooty', 'https://images.unsplash.com/photo-1589308078059-be1415eab4c3?auto=format&fit=crop&w=800&q=80'],
  ];
  for (const [k, url] of pairs) {
    if (text.includes(k)) return url;
  }
  const byCat = {
    museum: 'https://images.unsplash.com/photo-1554907984-15263bfd63bd?auto=format&fit=crop&w=800&q=80',
    food: 'https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=800&q=80',
    nature: 'https://images.unsplash.com/photo-1441974231531-c6227db76b6e?auto=format&fit=crop&w=800&q=80',
    shopping: 'https://images.unsplash.com/photo-1555529669-e69e7aa0ba9a?auto=format&fit=crop&w=800&q=80',
    culture: 'https://images.unsplash.com/photo-1548013146-72479768bada?auto=format&fit=crop&w=800&q=80',
  };
  return byCat[(item.category || '').toLowerCase()] || 'https://images.unsplash.com/photo-1469854523086-cc02fe5d8800?auto=format&fit=crop&w=800&q=80';
}

export default function Itinerary() {
  const { activeTrip, refreshAll } = useTrips();
  const [selectedDay, setSelectedDay] = useState(1);
  const [adding, setAdding] = useState(false);
  const [newAct, setNewAct] = useState({ activity: '', period: 'morning', start_time: '10:00', end_time: '12:00', location: '', estimated_cost: 0 });
  const [msg, setMsg] = useState('');

  if (!activeTrip) {
    return (
      <div className="p-10 text-center bg-white dark:bg-[#1F2937] rounded-2xl border border-slate-200 dark:border-slate-700">
        <h2 className="text-xl font-bold">No Active Itinerary</h2>
        <p className="text-sm text-slate-500 mt-1">Plan a trip first to view your timeline.</p>
        <Link to="/planner" className="mt-4 inline-block px-5 py-2.5 rounded-xl bg-[#12B8A6] text-white text-sm font-semibold">Go to Planner</Link>
      </div>
    );
  }

  const days = Array.from(new Set(activeTrip.itinerary.map((a) => a.day))).sort((a, b) => a - b);
  const dayItems = activeTrip.itinerary.filter((a) => a.day === selectedDay);

  const handleOptimize = async () => {
    await api.optimizeItinerary({ trip_id: activeTrip.id });
    await refreshAll();
    setMsg('Route optimized geographically to reduce backtracking.');
  };

  const handleRainBackup = async () => {
    await api.optimizeItinerary({ trip_id: activeTrip.id, day: selectedDay, adapt_rain: true });
    await refreshAll();
    setMsg(`Day ${selectedDay} outdoor slots swapped to indoor alternatives.`);
  };

  const handleDelete = async (id) => {
    await api.deleteActivity(id);
    await refreshAll();
  };

  const moveItem = async (idx, dir) => {
    const nextIdx = idx + dir;
    if (nextIdx < 0 || nextIdx >= dayItems.length) return;
    const ids = dayItems.map((i) => i.id);
    [ids[idx], ids[nextIdx]] = [ids[nextIdx], ids[idx]];
    await api.optimizeItinerary({ trip_id: activeTrip.id, day: selectedDay, activity_ids: ids });
    await refreshAll();
  };

  const handleAddActivity = async (e) => {
    e.preventDefault();
    await api.addActivity(activeTrip.id, { ...newAct, day: selectedDay, estimated_cost: Number(newAct.estimated_cost || 0) });
    setAdding(false);
    setNewAct({ activity: '', period: 'morning', start_time: '10:00', end_time: '12:00', location: '', estimated_cost: 0 });
    await refreshAll();
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="p-6 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">{activeTrip.title}</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            {activeTrip.origin} → {activeTrip.destination} · {activeTrip.start_date} to {activeTrip.end_date} · Budget ₹{Math.round(activeTrip.budget).toLocaleString()} · {activeTrip.travellers} traveller(s)
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button onClick={handleOptimize} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#12B8A6] text-white text-xs font-semibold"><Compass className="w-4 h-4" /> Optimize Route</button>
          <button onClick={handleRainBackup} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-amber-100 dark:bg-amber-900/30 text-amber-800 dark:text-amber-300 text-xs font-semibold"><CloudRain className="w-4 h-4" /> Indoor Rain Backup</button>
          <button onClick={() => setAdding(!adding)} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl border border-slate-300 dark:border-slate-600 text-xs font-semibold"><Plus className="w-4 h-4" /> Add Activity</button>
        </div>
      </div>

      {msg && <div className="p-3 rounded-xl bg-teal-50 dark:bg-teal-900/30 text-sm">{msg}</div>}

      {/* Day Tabs */}
      <div className="flex gap-2 overflow-x-auto pb-1">
        {(days.length ? days : [1]).map((d) => (
          <button
            key={d}
            onClick={() => setSelectedDay(d)}
            className={`px-4 py-2 rounded-xl text-sm font-semibold shrink-0 ${
              selectedDay === d ? 'bg-[#102A43] dark:bg-[#12B8A6] text-white' : 'bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700'
            }`}
          >
            Day {d}
          </button>
        ))}
      </div>

      {adding && (
        <form onSubmit={handleAddActivity} className="p-5 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 grid grid-cols-1 sm:grid-cols-3 gap-3 text-sm">
          <input required placeholder="Activity name" value={newAct.activity} onChange={(e) => setNewAct({ ...newAct, activity: e.target.value })} className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" />
          <input required placeholder="Location" value={newAct.location} onChange={(e) => setNewAct({ ...newAct, location: e.target.value })} className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" />
          <select value={newAct.period} onChange={(e) => setNewAct({ ...newAct, period: e.target.value })} className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800">
            <option value="morning">Morning</option><option value="afternoon">Afternoon</option><option value="evening">Evening</option>
          </select>
          <input type="number" placeholder="Cost (₹)" value={newAct.estimated_cost} onChange={(e) => setNewAct({ ...newAct, estimated_cost: e.target.value })} className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" />
          <button type="submit" className="px-4 py-2 rounded-xl bg-[#12B8A6] text-white font-semibold">Save Activity</button>
        </form>
      )}

      {/* Timeline Cards */}
      <div className="space-y-4">
        {dayItems.map((item, idx) => (
          <div key={item.id} className="rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 overflow-hidden flex flex-col md:flex-row shadow-xs">
            <img
              src={getLocationImage(item, activeTrip.destination)}
              alt={item.activity}
              className="w-full md:w-52 h-44 md:h-auto object-cover"
            />
            <div className="p-5 flex-1 flex flex-col justify-between gap-3">
              <div>
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span className="px-2.5 py-0.5 rounded-full bg-[#12B8A6]/15 text-[#0F9B8E] dark:text-[#12B8A6] font-bold uppercase">{item.period}</span>
                  <span className="flex items-center gap-1 text-slate-500"><Clock className="w-3.5 h-3.5" /> {item.start_time} – {item.end_time} ({item.duration_hours}h)</span>
                  <span className="text-slate-500">Hours: {item.opening_hours}</span>
                  <span className={`px-2 py-0.5 rounded-full ${item.is_outdoor ? 'bg-sky-50 text-sky-700 dark:bg-sky-900/30 dark:text-sky-300' : 'bg-purple-50 text-purple-700 dark:bg-purple-900/30 dark:text-purple-300'}`}>
                    {item.is_outdoor ? 'Outdoor' : 'Indoor'}
                  </span>
                  <DataBadge label={item.data_label} />
                </div>
                <h3 className="font-bold text-lg mt-2">{item.activity}</h3>
                <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">{item.description}</p>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-slate-100 dark:border-slate-700 text-xs">
                <div className="flex flex-wrap gap-4 text-slate-500">
                  {idx > 0 && <span className="text-[#12B8A6] font-semibold flex items-center gap-1"><Navigation className="w-3.5 h-3.5" /> {item.distance_from_prev_km} km · ~{item.travel_time_min} min</span>}
                  <span>Cost: ₹{Math.round(item.estimated_cost).toLocaleString()}</span>
                  <Link to={`/explore?q=${encodeURIComponent(activeTrip.destination)}`} className="text-[#12B8A6] font-semibold flex items-center gap-1 hover:underline"><MapPin className="w-3.5 h-3.5" /> View on Map</Link>
                </div>
                <div className="flex items-center gap-1.5">
                  <button onClick={() => moveItem(idx, -1)} disabled={idx === 0} className="p-1.5 rounded-lg border border-slate-200 dark:border-slate-600 disabled:opacity-40"><ArrowUp className="w-3.5 h-3.5" /></button>
                  <button onClick={() => moveItem(idx, 1)} disabled={idx === dayItems.length - 1} className="p-1.5 rounded-lg border border-slate-200 dark:border-slate-600 disabled:opacity-40"><ArrowDown className="w-3.5 h-3.5" /></button>
                  <button onClick={() => handleDelete(item.id)} className="p-1.5 rounded-lg border border-slate-200 dark:border-slate-600 text-rose-500 hover:bg-rose-50"><Trash2 className="w-3.5 h-3.5" /></button>
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

