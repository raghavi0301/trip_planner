import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Bell, CheckCheck, Trash2, AlertTriangle, Info, AlertCircle } from 'lucide-react';
import { useTrips } from '../context/TripContext';
import { api } from '../services/api';

const CATEGORIES = ['all', 'weather', 'budget', 'flight', 'train', 'bus', 'hotel_checkin', 'itinerary', 'departure', 'booking'];

export default function Notifications() {
  const { notifications, refreshAll } = useTrips();
  const [catFilter, setCatFilter] = useState('all');
  const [unreadOnly, setUnreadOnly] = useState(false);

  const filtered = notifications.filter((n) => {
    if (unreadOnly && n.is_read) return false;
    if (catFilter !== 'all' && n.category !== catFilter) return false;
    return true;
  });

  const markRead = async (id) => {
    await api.markNotificationRead(id);
    await refreshAll();
  };

  const markAll = async () => {
    await api.markAllNotificationsRead();
    await refreshAll();
  };

  const remove = async (id) => {
    await api.deleteNotification(id);
    await refreshAll();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2"><Bell className="w-6 h-6 text-[#12B8A6]" /> Notification Centre</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Smart alerts from your stored trips, bookings, weather & budget thresholds. (Push notifications require FCM client config; in-app alerts active.)
          </p>
        </div>
        <button onClick={markAll} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#12B8A6] text-white text-xs font-semibold">
          <CheckCheck className="w-4 h-4" /> Mark All Read
        </button>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-1.5">
          {CATEGORIES.map((c) => (
            <button
              key={c}
              onClick={() => setCatFilter(c)}
              className={`px-3 py-1.5 rounded-xl text-xs font-semibold capitalize ${
                catFilter === c ? 'bg-[#102A43] dark:bg-[#12B8A6] text-white' : 'bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700'
              }`}
            >
              {c.replace('_', ' ')}
            </button>
          ))}
        </div>
        <label className="flex items-center gap-2 text-xs font-semibold cursor-pointer">
          <input type="checkbox" checked={unreadOnly} onChange={(e) => setUnreadOnly(e.target.checked)} className="accent-[#12B8A6]" />
          Unread only
        </label>
      </div>

      <div className="space-y-3">
        {filtered.length === 0 ? (
          <div className="p-8 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 text-center text-sm text-slate-500">
            No notifications match your filter.
          </div>
        ) : (
          filtered.map((n) => {
            const Icon = n.priority === 'important' ? AlertCircle : n.priority === 'warning' ? AlertTriangle : Info;
            return (
              <div key={n.id} className={`p-4 rounded-2xl border flex items-start justify-between gap-4 ${
                n.is_read
                  ? 'bg-white dark:bg-[#1F2937] border-slate-200 dark:border-slate-700 opacity-75'
                  : 'bg-teal-50/50 dark:bg-teal-900/20 border-teal-200 dark:border-teal-800'
              }`}>
                <div className="flex gap-3">
                  <Icon className={`w-5 h-5 mt-0.5 shrink-0 ${n.priority === 'important' ? 'text-rose-500' : n.priority === 'warning' ? 'text-amber-500' : 'text-[#12B8A6]'}`} />
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-[10px] uppercase font-bold px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800">{n.category}</span>
                      <span className="text-[10px] uppercase font-bold text-slate-500">{n.priority}</span>
                    </div>
                    <h3 className="font-bold text-sm mt-1">{n.title}</h3>
                    <p className="text-xs text-slate-600 dark:text-slate-300 mt-0.5">{n.message}</p>
                    <div className="flex gap-3 mt-2 text-xs">
                      {n.booking_id && <Link to="/bookings" className="text-[#12B8A6] font-semibold hover:underline">Open Booking</Link>}
                      {n.trip_id && <Link to="/itinerary" className="text-[#12B8A6] font-semibold hover:underline">Open Itinerary</Link>}
                      {!n.is_read && <button onClick={() => markRead(n.id)} className="text-slate-500 hover:underline">Mark read</button>}
                    </div>
                  </div>
                </div>
                <button onClick={() => remove(n.id)} className="p-1.5 text-slate-400 hover:text-rose-500"><Trash2 className="w-4 h-4" /></button>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}

