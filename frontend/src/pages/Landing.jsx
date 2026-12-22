import React from 'react';
import { Link } from 'react-router-dom';
import { Compass, PlaneTakeoff, MapPin, Wallet, Bot, ShieldCheck, ArrowRight, Ticket } from 'lucide-react';
import ThemeToggle from '../components/ThemeToggle';
import { useAuth } from '../context/AuthContext';

const FEATURES = [
  { icon: PlaneTakeoff, title: 'AI Trip Planner', desc: 'Budget-aware schedules tailored to your preferences, dates, and group size.' },
  { icon: MapPin, title: 'Interactive Explore & Map', desc: 'Search attractions, hotels, food, and compute walking or driving routes.' },
  { icon: Ticket, title: 'Bookings & Reminders', desc: 'Separate upcoming bookings and history with smart check-in alerts.' },
  { icon: Wallet, title: 'Expense & FX Tracker', desc: 'Multi-currency logging to INR, planned vs actual charts, and threshold warnings.' },
  { icon: Bot, title: 'Multilingual Voice AI', desc: 'English, Tamil, and Hindi voice/text assistant coordinating your whole trip.' },
  { icon: ShieldCheck, title: 'Private & Persistent', desc: 'JWT authentication, personal preferences, and saved trip history.' },
];

export default function Landing() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-[#F5F8FA] dark:bg-[#101827] text-[#102A43] dark:text-slate-100">
      <header className="sticky top-0 z-30 bg-white/90 dark:bg-[#1F2937]/90 backdrop-blur border-b border-slate-200 dark:border-slate-700">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-[#102A43] dark:bg-[#12B8A6] text-white flex items-center justify-center">
              <Compass className="w-5 h-5" />
            </div>
            <span className="font-bold text-lg tracking-tight">SoonaPaana <span className="text-[#12B8A6]">AI</span></span>
          </div>
          <div className="flex items-center gap-3">
            <ThemeToggle />
            {user ? (
              <Link to="/dashboard" className="px-4 py-2 rounded-xl bg-[#12B8A6] hover:bg-[#0F9B8E] text-white text-sm font-semibold">
                Go to Dashboard
              </Link>
            ) : (
              <>
                <Link to="/login" className="px-4 py-2 rounded-xl text-sm font-semibold hover:bg-slate-100 dark:hover:bg-slate-800">
                  Login
                </Link>
                <Link to="/register" className="px-4 py-2 rounded-xl bg-[#12B8A6] hover:bg-[#0F9B8E] text-white text-sm font-semibold">
                  Create Account
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-14 grid grid-cols-1 lg:grid-cols-2 gap-10 items-center">
        <div>
          <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#12B8A6]/15 text-[#0F9B8E] dark:text-[#12B8A6] text-xs font-semibold mb-4">
            Intelligent, Budget-Aware Travel Companion
          </span>
          <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight leading-tight">
            Plan, Budget & Explore Every Journey with <span className="text-[#12B8A6]">SoonaPaana AI</span>
          </h1>
          <p className="mt-4 text-base text-slate-600 dark:text-slate-300 max-w-xl">
            Personalized itineraries, live currency conversion, weather-smart backups, interactive maps, booking management, and multilingual voice assistance — all synced to your personal account.
          </p>
          <div className="mt-7 flex flex-wrap gap-3">
            <Link
              to={user ? '/planner' : '/login'}
              className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-[#12B8A6] hover:bg-[#0F9B8E] text-white font-semibold shadow-sm"
            >
              Start Planning <ArrowRight className="w-4 h-4" />
            </Link>
            <Link
              to="/register"
              className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 font-semibold hover:bg-slate-50 dark:hover:bg-slate-800"
            >
              Create Free Account
            </Link>
          </div>
        </div>

        <div className="rounded-3xl overflow-hidden shadow-xl border border-slate-200 dark:border-slate-700 h-80 sm:h-96 relative">
          <img
            src="https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1200&q=80"
            alt="Travel destination"
            className="w-full h-full object-cover"
          />
          <div className="absolute inset-0 bg-gradient-to-t from-[#102A43]/80 via-transparent to-transparent" />
          <div className="absolute bottom-5 left-5 right-5 text-white">
            <p className="text-xs uppercase tracking-wider text-[#12B8A6] font-bold">Smart Itinerary + Live FX + Maps</p>
            <p className="text-lg font-bold mt-0.5">From budget student trips to family vacations</p>
          </div>
        </div>
      </section>

      <section className="max-w-7xl mx-auto px-4 sm:px-6 pb-16">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {FEATURES.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="p-6 rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 shadow-xs">
              <div className="w-10 h-10 rounded-xl bg-[#12B8A6]/15 text-[#12B8A6] flex items-center justify-center mb-3">
                <Icon className="w-5 h-5" />
              </div>
              <h3 className="font-bold text-base">{title}</h3>
              <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">{desc}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

