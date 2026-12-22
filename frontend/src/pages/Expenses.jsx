import React, { useEffect, useState } from 'react';
import { BarChart, Bar, PieChart, Pie, Cell, LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { PlusCircle, Trash2, Coins, AlertTriangle } from 'lucide-react';
import { useTrips } from '../context/TripContext';
import { api } from '../services/api';
import DataBadge from '../components/DataBadge';

const CURRENCIES = ['INR', 'SGD', 'USD', 'EUR', 'GBP', 'AED', 'THB', 'JPY', 'AUD'];
const CATEGORIES = ['food', 'transport', 'accommodation', 'shopping', 'entertainment', 'other'];
const COLORS = ['#12B8A6', '#3B82F6', '#F59E0B', '#8B5CF6', '#EC4899', '#64748B'];

export default function Expenses() {
  const { activeTrip, refreshAll } = useTrips();
  const [summary, setSummary] = useState(null);
  const [form, setForm] = useState({
    description: '',
    category: 'food',
    amount: '',
    currency: activeTrip?.currency_code || 'INR',
    date: new Date().toISOString().slice(0, 10),
  });
  const [fxAmount, setFxAmount] = useState(100);
  const [fxFrom, setFxFrom] = useState(activeTrip?.currency_code || 'SGD');
  const [fxTo, setFxTo] = useState('INR');
  const [fxRes, setFxRes] = useState(null);

  const load = async () => {
    const s = await api.getExpenseSummary(activeTrip?.id);
    setSummary(s);
  };

  useEffect(() => {
    load();
    api.convertCurrency(fxAmount, fxFrom, fxTo).then(setFxRes).catch(() => {});
  }, [activeTrip]);

  const handleAdd = async (e) => {
    e.preventDefault();
    await api.createExpense({
      ...form,
      trip_id: activeTrip?.id || null,
      amount: Number(form.amount),
    });
    setForm({ ...form, description: '', amount: '' });
    await load();
    await refreshAll();
  };

  const handleDelete = async (id) => {
    await api.deleteExpense(id);
    await load();
  };

  const handleConvert = async (e) => {
    e.preventDefault();
    const res = await api.convertCurrency(fxAmount, fxFrom, fxTo);
    setFxRes(res);
  };

  const pieData = summary
    ? Object.entries(summary.by_category)
        .filter(([, v]) => v > 0)
        .map(([k, v]) => ({ name: k, value: v }))
    : [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Expense Manager & Currency Converter</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">Multi-currency expense logging with 80%, 90%, and 100% budget alerts.</p>
      </div>

      {summary && summary.alert_level !== 'ok' && (
        <div className="p-4 rounded-2xl bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 flex items-center gap-3 text-sm text-amber-800 dark:text-amber-200">
          <AlertTriangle className="w-5 h-5 shrink-0" />
          <span>
            {summary.alert_level === 'exceeded'
              ? `100%+ Budget Exceeded! Spent ₹${Math.round(summary.total_spent_inr).toLocaleString()} vs ₹${Math.round(summary.total_budget_inr).toLocaleString()}.`
              : `Budget Alert (${summary.percent_used}% used) — approaching your limit.`}
          </span>
        </div>
      )}

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 p-5 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 space-y-4">
          <h2 className="font-bold text-sm">Planned vs Actual Spending (INR)</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={summary?.planned_vs_actual || []}>
                <XAxis dataKey="category" fontSize={12} />
                <YAxis fontSize={12} />
                <Tooltip />
                <Legend />
                <Bar dataKey="planned" name="Planned (₹)" fill="#94a3b8" radius={[4, 4, 0, 0]} />
                <Bar dataKey="actual" name="Actual (₹)" fill="#12B8A6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Currency Converter */}
        <div className="p-5 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-sm flex items-center gap-1.5"><Coins className="w-4 h-4 text-amber-500" /> Currency Converter</h2>
            <DataBadge label={fxRes?.data_label || 'Live'} />
          </div>
          <form onSubmit={handleConvert} className="space-y-2.5 text-sm">
            <input type="number" step="any" value={fxAmount} onChange={(e) => setFxAmount(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" />
            <div className="grid grid-cols-2 gap-2">
              <select value={fxFrom} onChange={(e) => setFxFrom(e.target.value)} className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800">{CURRENCIES.map((c) => <option key={c}>{c}</option>)}</select>
              <select value={fxTo} onChange={(e) => setFxTo(e.target.value)} className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800">{CURRENCIES.map((c) => <option key={c}>{c}</option>)}</select>
            </div>
            <button type="submit" className="w-full py-2 rounded-xl bg-[#102A43] text-white font-semibold">Convert</button>
          </form>
          {fxRes && (
            <div className="p-3 rounded-xl bg-teal-50 dark:bg-teal-900/20 text-xs space-y-1">
              <p>1 {fxRes.from_currency} = {fxRes.rate} {fxRes.to_currency} ({fxRes.last_updated})</p>
              <p className="text-lg font-bold">{fxRes.converted_amount.toLocaleString()} {fxRes.to_currency}</p>
              <p>INR Equivalent: ₹{fxRes.inr_equivalent.toLocaleString()}</p>
            </div>
          )}
        </div>
      </div>

      {/* Category Distribution & Daily Spending */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="p-5 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700">
          <h2 className="font-bold text-sm mb-3">Category Distribution</h2>
          <div className="h-56">
            {pieData.length ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={pieData} dataKey="value" nameKey="name" innerRadius={45} outerRadius={80}>
                    {pieData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            ) : <p className="text-xs text-slate-400 text-center py-16">No expenses yet.</p>}
          </div>
        </div>
        <div className="p-5 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700">
          <h2 className="font-bold text-sm mb-3">Daily Spending Trend</h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={summary?.daily_spending || []}>
                <XAxis dataKey="date" fontSize={11} />
                <YAxis fontSize={11} />
                <Tooltip />
                <Line type="monotone" dataKey="amount" stroke="#12B8A6" strokeWidth={2.5} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Add Expense & List */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <form onSubmit={handleAdd} className="p-5 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 space-y-3 text-sm">
          <h2 className="font-bold flex items-center gap-1.5"><PlusCircle className="w-4 h-4 text-[#12B8A6]" /> Add Expense</h2>
          <input required placeholder="Description" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" />
          <div className="grid grid-cols-2 gap-2">
            <input type="number" step="any" required placeholder="Amount" value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" />
            <select value={form.currency} onChange={(e) => setForm({ ...form, currency: e.target.value })} className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800">{CURRENCIES.map((c) => <option key={c}>{c}</option>)}</select>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 capitalize">{CATEGORIES.map((c) => <option key={c}>{c}</option>)}</select>
            <input type="date" value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800" />
          </div>
          <button type="submit" className="w-full py-2.5 rounded-xl bg-[#12B8A6] text-white font-semibold">Save Expense</button>
        </form>

        <div className="lg:col-span-2 p-5 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700">
          <h2 className="font-bold text-sm mb-3">Expense Ledger</h2>
          <div className="divide-y divide-slate-100 dark:divide-slate-700">
            {(summary?.expenses || []).map((e) => (
              <div key={e.id} className="py-3 flex items-center justify-between text-sm">
                <div>
                  <p className="font-semibold">{e.description}</p>
                  <p className="text-xs text-slate-500 capitalize">{e.category} · {e.date} · {e.amount} {e.currency}</p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="font-bold">₹{Math.round(e.inr_amount).toLocaleString()}</span>
                  <DataBadge label={e.rate_label} />
                  <button onClick={() => handleDelete(e.id)} className="text-slate-400 hover:text-rose-500"><Trash2 className="w-4 h-4" /></button>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

