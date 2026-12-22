import React, { useEffect, useState } from 'react';
import { Ticket, PlusCircle, Trash2, ExternalLink, XCircle, CheckCircle, Search, Plane, Building2 } from 'lucide-react';
import { useTrips } from '../context/TripContext';
import { api } from '../services/api';
import DataBadge from '../components/DataBadge';

const TABS = [
  { key: 'upcoming', label: 'Upcoming Bookings' },
  { key: 'ongoing', label: 'Ongoing' },
  { key: 'completed', label: 'Completed' },
  { key: 'cancelled', label: 'Cancelled' },
  { key: 'all', label: 'All Bookings' },
];

export default function Bookings() {
  const { bookings, activeTrip, refreshAll } = useTrips();
  const [tab, setTab] = useState('upcoming');

  // Search & Book Flights / Hotels state
  const [searchOrigin, setSearchOrigin] = useState(activeTrip?.origin || 'Chennai');
  const [searchDest, setSearchDest] = useState(activeTrip?.destination || 'Singapore');
  const [searchDate, setSearchDate] = useState(activeTrip?.start_date || new Date().toISOString().slice(0, 10));
  const [options, setOptions] = useState({ transport: [], hotels: [] });
  const [savedBanner, setSavedBanner] = useState('');

  const [form, setForm] = useState({
    booking_type: 'flight',
    provider: '',
    title: '',
    reference: 'MAN-REF',
    source_location: '',
    destination_location: activeTrip?.destination || '',
    departure: '',
    arrival: '',
    booking_date: new Date().toISOString().slice(0, 10),
    passenger_details: '',
    amount: '',
    payment_status: 'Pending',
    status: 'Booked (manually recorded)',
    check_in_info: '',
    external_url: '',
  });

  const runSearch = async (e) => {
    e?.preventDefault();
    const res = await api.searchBookingOptions(searchOrigin, searchDest, activeTrip?.travellers || 1, 2);
    setOptions(res);
  };

  useEffect(() => {
    runSearch();
  }, []);

  const filtered = bookings.filter((b) => {
    if (tab === 'upcoming') return ['Pending', 'Booked (manually recorded)', 'Confirmed'].includes(b.status);
    if (tab === 'ongoing') return b.status === 'Ongoing';
    if (tab === 'completed') return b.status === 'Completed';
    if (tab === 'cancelled') return b.status === 'Cancelled';
    return true;
  });

  const handleBookOption = async (opt) => {
    await api.createBooking({
      trip_id: activeTrip?.id || null,
      booking_type: opt.booking_type,
      provider: opt.provider,
      title: opt.title,
      reference: `DEMO-${Math.random().toString(36).substring(2, 7).toUpperCase()}`,
      source_location: opt.source_location,
      destination_location: opt.destination_location,
      booking_date: searchDate,
      departure: `${searchDate} 09:00`,
      amount: opt.amount,
      payment_status: 'Pending External Payment',
      status: 'Booked (manually recorded)',
      external_url: opt.external_url,
      notes: 'Saved from Search & Book (Demo option — complete payment on provider site).',
    });
    await refreshAll();
    setSavedBanner(`Saved "${opt.title}" to Upcoming Bookings! Use the Provider link to complete live checkout.`);
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    await api.createBooking({
      ...form,
      trip_id: activeTrip?.id || null,
      amount: Number(form.amount || 0),
    });
    setForm({ ...form, provider: '', title: '', amount: '', external_url: '' });
    await refreshAll();
  };

  const updateStatus = async (b, nextStatus) => {
    await api.updateBooking(b.id, {
      trip_id: b.trip_id,
      booking_type: b.booking_type,
      provider: b.provider,
      title: b.title,
      reference: b.reference,
      source_location: b.source_location,
      destination_location: b.destination_location,
      departure: b.departure,
      arrival: b.arrival,
      booking_date: b.booking_date,
      passenger_details: b.passenger_details,
      amount: b.amount,
      payment_status: b.payment_status,
      status: nextStatus,
      check_in_info: b.check_in_info,
      cancellation_info: b.cancellation_info,
      external_url: b.external_url,
      notes: b.notes,
    });
    await refreshAll();
  };

  const handleDelete = async (id) => {
    await api.deleteBooking(id);
    await refreshAll();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2"><Ticket className="w-6 h-6 text-[#12B8A6]" /> Flights, Hotels & Booking Manager</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Search flight & hotel options, open external provider sites to book, and manage your Upcoming Bookings & History.
        </p>
      </div>

      {/* Search & Book Flights / Hotels */}
      <div className="p-5 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-bold text-base">Search Flights, Trains & Hotels</h2>
          <DataBadge label="Demo" />
        </div>

        <form onSubmit={runSearch} className="grid grid-cols-1 sm:grid-cols-4 gap-3 text-sm">
          <input value={searchOrigin} onChange={(e) => setSearchOrigin(e.target.value)} placeholder="Origin (e.g. Chennai)" className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" />
          <input value={searchDest} onChange={(e) => setSearchDest(e.target.value)} placeholder="Destination (e.g. Singapore)" className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" />
          <input type="date" value={searchDate} onChange={(e) => setSearchDate(e.target.value)} className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" />
          <button type="submit" className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-xl bg-[#12B8A6] text-white font-semibold">
            <Search className="w-4 h-4" /> Search Options
          </button>
        </form>

        {savedBanner && <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-900/30 border border-emerald-200 dark:border-emerald-700 text-xs text-emerald-800 dark:text-emerald-200">{savedBanner}</div>}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="space-y-2.5">
            <p className="text-xs font-bold uppercase text-slate-500 flex items-center gap-1.5"><Plane className="w-3.5 h-3.5 text-[#12B8A6]" /> Flights & Transit</p>
            {options.transport.map((opt) => (
              <div key={opt.id} className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 flex flex-wrap items-center justify-between gap-2 text-xs">
                <div>
                  <p className="font-bold text-sm">{opt.title}</p>
                  <p className="text-slate-500">{opt.provider} · {opt.duration} · Est. ₹{Math.round(opt.amount).toLocaleString()}</p>
                </div>
                <div className="flex gap-2">
                  <a href={opt.external_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-[#12B8A6] text-white font-semibold">Book <ExternalLink className="w-3 h-3" /></a>
                </div>
              </div>
            ))}
          </div>

          <div className="space-y-2.5">
            <p className="text-xs font-bold uppercase text-slate-500 flex items-center gap-1.5"><Building2 className="w-3.5 h-3.5 text-[#12B8A6]" /> Hotels & Stays</p>
            {options.hotels.map((opt) => (
              <div key={opt.id} className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 flex flex-wrap items-center justify-between gap-2 text-xs">
                <div>
                  <p className="font-bold text-sm">{opt.title}</p>
                  <p className="text-slate-500">{opt.provider} · {opt.duration} · Est. ₹{Math.round(opt.amount).toLocaleString()}</p>
                </div>
                <div className="flex gap-2">
                  <a href={opt.external_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-[#12B8A6] text-white font-semibold">Book <ExternalLink className="w-3 h-3" /></a>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2">
        {TABS.map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            className={`px-4 py-2 rounded-xl text-xs font-semibold ${
              tab === t.key ? 'bg-[#12B8A6] text-white' : 'bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Add Manual Booking Form */}
        <form onSubmit={handleCreate} className="p-5 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 space-y-3 text-sm h-fit">
          <h2 className="font-bold flex items-center gap-2"><PlusCircle className="w-4 h-4 text-[#12B8A6]" /> Add Booking (Manual)</h2>
          <select value={form.booking_type} onChange={(e) => setForm({ ...form, booking_type: e.target.value })} className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800">
            <option value="flight">Flight</option><option value="train">Train</option><option value="bus">Bus</option><option value="hotel">Hotel</option><option value="other">Other</option>
          </select>
          <input required placeholder="Provider (e.g. IndiGo / IRCTC / Booking.com)" value={form.provider} onChange={(e) => setForm({ ...form, provider: e.target.value })} className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" />
          <input required placeholder="Title (e.g. MAA → SIN 6E-1013)" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" />
          <div className="grid grid-cols-2 gap-2">
            <input placeholder="Reference" value={form.reference} onChange={(e) => setForm({ ...form, reference: e.target.value })} className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" />
            <input type="date" required value={form.booking_date} onChange={(e) => setForm({ ...form, booking_date: e.target.value })} className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" />
          </div>
          <div className="grid grid-cols-2 gap-2">
            <input placeholder="Source" value={form.source_location} onChange={(e) => setForm({ ...form, source_location: e.target.value })} className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" />
            <input placeholder="Destination" value={form.destination_location} onChange={(e) => setForm({ ...form, destination_location: e.target.value })} className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" />
          </div>
          <div className="grid grid-cols-2 gap-2">
            <input type="number" placeholder="Amount (₹)" value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" />
            <select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })} className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800">
              <option value="Booked (manually recorded)">Booked (manually recorded)</option>
              <option value="Pending">Pending</option>
              <option value="Completed">Completed</option>
              <option value="Cancelled">Cancelled</option>
            </select>
          </div>
          <input placeholder="External provider URL (optional)" value={form.external_url} onChange={(e) => setForm({ ...form, external_url: e.target.value })} className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" />
          <button type="submit" className="w-full py-2.5 rounded-xl bg-[#12B8A6] text-white font-semibold">Save Booking</button>
        </form>

        {/* List */}
        <div className="lg:col-span-2 space-y-3">
          {filtered.length === 0 ? (
            <div className="p-8 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 text-center text-sm text-slate-500">
              No bookings in this tab.
            </div>
          ) : (
            filtered.map((b) => (
              <div key={b.id} className="p-5 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 space-y-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="px-2 py-0.5 rounded bg-[#12B8A6]/15 text-[#0F9B8E] dark:text-[#12B8A6] text-xs font-bold uppercase">{b.booking_type}</span>
                    <span className="px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-xs font-semibold">{b.status}</span>
                    <span className="px-2 py-0.5 rounded bg-amber-100 dark:bg-amber-900/30 text-amber-800 dark:text-amber-300 text-[10px] font-semibold">{b.source}</span>
                  </div>
                  <span className="font-bold text-base">₹{Math.round(b.amount).toLocaleString()}</span>
                </div>

                <h3 className="font-bold text-base">{b.provider} · {b.title}</h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Ref: <strong>{b.reference}</strong> · Date: {b.booking_date} {b.departure ? `· ${b.departure}` : ''} {b.source_location ? `· ${b.source_location} → ${b.destination_location}` : ''}
                </p>
                {b.check_in_info && <p className="text-xs text-slate-500">Check-in: {b.check_in_info}</p>}

                <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-slate-100 dark:border-slate-700 text-xs">
                  {!['Completed', 'Cancelled'].includes(b.status) && (
                    <>
                      <button onClick={() => updateStatus(b, 'Completed')} className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-emerald-50 dark:bg-emerald-900/20 text-emerald-700 dark:text-emerald-300 font-semibold"><CheckCircle className="w-3.5 h-3.5" /> Mark Completed</button>
                      <button onClick={() => updateStatus(b, 'Cancelled')} className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-rose-50 dark:bg-rose-900/20 text-rose-700 dark:text-rose-300 font-semibold"><XCircle className="w-3.5 h-3.5" /> Cancel</button>
                    </>
                  )}
                  {b.external_url && (
                    <a href={b.external_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-slate-200 dark:border-slate-600 text-[#12B8A6] font-semibold">
                      Provider Site <ExternalLink className="w-3.5 h-3.5" />
                    </a>
                  )}
                  <button onClick={() => handleDelete(b.id)} className="ml-auto p-1.5 text-slate-400 hover:text-rose-500"><Trash2 className="w-4 h-4" /></button>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
