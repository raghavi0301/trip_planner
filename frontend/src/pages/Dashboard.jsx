import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  PlaneTakeoff,
  Wallet,
  CloudSun,
  Droplets,
  CalendarDays,
  Bell,
  Ticket,
  ArrowRight,
  Users,
} from 'lucide-react';
import { useTrips } from '../context/TripContext';
import { api } from '../services/api';
import DataBadge from '../components/DataBadge';

export default function Dashboard() {
  const { activeTrip, bookings, notifications } = useTrips();
  const [expenseSummary, setExpenseSummary] = useState(null);
  const [weather, setWeather] = useState(null);

  useEffect(() => {
    if (!activeTrip) return;
    api.getExpenseSummary(activeTrip.id).then(setExpenseSummary).catch(() => {});
    api.getWeather(activeTrip.destination).then(setWeather).catch(() => {});
  }, [activeTrip]);

  const upcomingBookings = bookings.filter((b) => !['Completed', 'Cancelled'].includes(b.status));
  const nextActivities = (activeTrip?.itinerary || []).slice(0, 3);
  const recentNotifs = notifications.slice(0, 4);

  const budget = activeTrip?.budget || 0;
  const spent = expenseSummary?.total_spent_inr || 0;
  const remaining = Math.round(budget - spent);
  const pct = budget > 0 ? Math.min(100, Math.round((spent / budget) * 100)) : 0;

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="rounded-2xl bg-gradient-to-r from-[#102A43] to-[#1D4E73] text-white p-6 flex flex-wrap items-center justify-between gap-4 shadow-sm">
        <div>
          <h1 className="text-2xl font-bold">Where would you like to explore next?</h1>
          <p className="text-sm text-slate-200 mt-1">Plan a budget-smart trip or manage your upcoming bookings and itinerary.</p>
        </div>
        <Link
          to="/planner"
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#12B8A6] hover:bg-[#0F9B8E] text-white font-semibold text-sm"
        >
          <PlaneTakeoff className="w-4 h-4" /> Plan a Trip
        </Link>
      </div>

      {/* Active Trip + Budget + Weather */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="p-5 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 shadow-xs space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-[#12B8A6]">Active Trip</span>
            {activeTrip && <DataBadge label={activeTrip.data_label} />}
          </div>
          {activeTrip ? (
            <>
              <h2 className="text-lg font-bold">{activeTrip.origin} → {activeTrip.destination}</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                {activeTrip.start_date} to {activeTrip.end_date} · <Users className="w-3.5 h-3.5 inline" /> {activeTrip.travellers} traveller(s)
              </p>
              <p className="text-sm font-semibold">Budget: ₹{Math.round(activeTrip.budget).toLocaleString()}</p>
              <Link to="/itinerary" className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#12B8A6] hover:underline pt-1">
                View Itinerary <ArrowRight className="w-4 h-4" />
              </Link>
            </>
          ) : (
            <p className="text-sm text-slate-500">No active trip yet. Click "Plan a Trip" to create one.</p>
          )}
        </div>

        <div className="p-5 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 shadow-xs space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
              <Wallet className="w-4 h-4 text-[#12B8A6]" /> Budget Overview
            </span>
            <Link to="/expenses" className="text-xs font-semibold text-[#12B8A6] hover:underline">Manage</Link>
          </div>
          <div className="grid grid-cols-3 gap-2 text-center text-xs">
            <div className="p-2 rounded-xl bg-slate-50 dark:bg-slate-800"><p className="text-slate-500">Budget</p><p className="font-bold mt-0.5">₹{Math.round(budget).toLocaleString()}</p></div>
            <div className="p-2 rounded-xl bg-slate-50 dark:bg-slate-800"><p className="text-slate-500">Spent</p><p className="font-bold mt-0.5">₹{Math.round(spent).toLocaleString()}</p></div>
            <div className="p-2 rounded-xl bg-slate-50 dark:bg-slate-800"><p className="text-slate-500">Left</p><p className={`font-bold mt-0.5 ${remaining < 0 ? 'text-rose-500' : 'text-emerald-500'}`}>₹{remaining.toLocaleString()}</p></div>
          </div>
          <div className="w-full h-2.5 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
            <div className={`h-full ${pct >= 90 ? 'bg-rose-500' : pct >= 80 ? 'bg-amber-500' : 'bg-[#12B8A6]'}`} style={{ width: `${pct}%` }} />
          </div>
          <p className="text-xs text-slate-500">{pct}% utilized</p>
        </div>

        <div className="p-5 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 shadow-xs space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
              <CloudSun className="w-4 h-4 text-amber-500" /> Weather
            </span>
            <DataBadge label={weather?.data_label || 'Demo'} />
          </div>
          {weather ? (
            <>
              <div className="flex items-baseline gap-2">
                <span className="text-3xl font-bold">{weather.current.temp_c}°C</span>
                <span className="text-sm text-slate-500 dark:text-slate-300">{weather.destination} · {weather.current.condition}</span>
              </div>
              <p className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-2">
                <Droplets className="w-3.5 h-3.5 text-sky-500" /> Rain: {weather.current.rain_probability}% · Humidity: {weather.current.humidity}%
              </p>
            </>
          ) : (
            <p className="text-sm text-slate-500">Select or plan a trip to view destination weather.</p>
          )}
        </div>
      </div>

      {/* Upcoming Bookings + Next 3 Activities + Recent Notifications */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="p-5 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 shadow-xs space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-sm flex items-center gap-2"><Ticket className="w-4 h-4 text-[#12B8A6]" /> Upcoming Bookings</h2>
            <Link to="/bookings" className="text-xs font-semibold text-[#12B8A6] hover:underline">View All</Link>
          </div>
          {upcomingBookings.length === 0 ? (
            <p className="text-xs text-slate-500 py-4">No upcoming bookings. Add one in My Bookings.</p>
          ) : (
            upcomingBookings.slice(0, 3).map((b) => (
              <div key={b.id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/80 border border-slate-100 dark:border-slate-700 text-xs space-y-1">
                <div className="flex justify-between">
                  <span className="uppercase font-bold text-[#12B8A6]">{b.booking_type}</span>
                  <span className="px-1.5 py-0.5 rounded bg-slate-200 dark:bg-slate-700 text-[10px]">{b.status}</span>
                </div>
                <p className="font-semibold text-sm">{b.provider} · {b.title}</p>
                <p className="text-slate-500 dark:text-slate-400">Ref: {b.reference} · {b.departure || b.booking_date}</p>
              </div>
            ))
          )}
        </div>

        <div className="p-5 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 shadow-xs space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-sm flex items-center gap-2"><CalendarDays className="w-4 h-4 text-[#12B8A6]" /> Next Activities</h2>
            <Link to="/itinerary" className="text-xs font-semibold text-[#12B8A6] hover:underline">Full Timeline</Link>
          </div>
          {nextActivities.length === 0 ? (
            <p className="text-xs text-slate-500 py-4">No scheduled activities yet.</p>
          ) : (
            nextActivities.map((a) => (
              <div key={a.id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/80 border border-slate-100 dark:border-slate-700 text-xs">
                <span className="text-[#12B8A6] font-semibold">Day {a.day} · {a.start_time}</span>
                <p className="font-semibold text-sm mt-0.5">{a.activity}</p>
                <p className="text-slate-500 dark:text-slate-400">{a.location}</p>
              </div>
            ))
          )}
        </div>

        <div className="p-5 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 shadow-xs space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-sm flex items-center gap-2"><Bell className="w-4 h-4 text-amber-500" /> Recent Notifications</h2>
            <Link to="/notifications" className="text-xs font-semibold text-[#12B8A6] hover:underline">Open Centre</Link>
          </div>
          {recentNotifs.length === 0 ? (
            <p className="text-xs text-slate-500 py-4">All caught up!</p>
          ) : (
            recentNotifs.map((n) => (
              <div key={n.id} className={`p-3 rounded-xl border text-xs ${n.is_read ? 'bg-slate-50 dark:bg-slate-800/50 border-slate-100 dark:border-slate-700 opacity-75' : 'bg-teal-50/60 dark:bg-teal-900/20 border-teal-200 dark:border-teal-800'}`}>
                <p className="font-semibold">{n.title}</p>
                <p className="text-slate-600 dark:text-slate-300 mt-0.5">{n.message}</p>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}

