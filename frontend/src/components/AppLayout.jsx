import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  Compass,
  LayoutDashboard,
  PlaneTakeoff,
  CalendarDays,
  MapPin,
  Wallet,
  Ticket,
  Bell,
  Bot,
  User,
  Settings,
  Menu,
  X,
  ChevronLeft,
  ChevronRight,
  Search,
  LogOut,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useTrips } from '../context/TripContext';
import ThemeToggle from './ThemeToggle';

const NAV = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/planner', label: 'Plan a Trip', icon: PlaneTakeoff },
  { to: '/itinerary', label: 'My Itinerary', icon: CalendarDays },
  { to: '/explore', label: 'Explore & Map', icon: MapPin },
  { to: '/expenses', label: 'Expenses', icon: Wallet },
  { to: '/bookings', label: 'My Bookings', icon: Ticket },
  { to: '/notifications', label: 'Notifications', icon: Bell },
  { to: '/assistant', label: 'AI Assistant', icon: Bot },
  { to: '/profile', label: 'My Profile', icon: User },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export default function AppLayout({ children }) {
  const { user, logout } = useAuth();
  const { notifications } = useTrips();
  const location = useLocation();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [profileMenu, setProfileMenu] = useState(false);
  const [searchQ, setSearchQ] = useState('');

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  const handleSearch = (e) => {
    e.preventDefault();
    if (searchQ.trim()) {
      navigate(`/explore?q=${encodeURIComponent(searchQ.trim())}`);
      setSearchQ('');
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen flex bg-[#F5F8FA] dark:bg-[#101827] text-[#102A43] dark:text-slate-100 transition-colors">
      {/* Desktop Collapsible Sidebar */}
      <aside
        className={`hidden lg:flex flex-col sticky top-0 h-screen bg-white dark:bg-[#1F2937] border-r border-slate-200 dark:border-slate-700/80 transition-all duration-200 ${
          collapsed ? 'w-20' : 'w-64'
        }`}
      >
        <div className="h-16 px-4 flex items-center justify-between border-b border-slate-200 dark:border-slate-700/80">
          <Link to="/dashboard" className="flex items-center gap-2.5 overflow-hidden">
            <div className="w-9 h-9 rounded-xl bg-[#102A43] dark:bg-[#12B8A6] text-white flex items-center justify-center shrink-0">
              <Compass className="w-5 h-5" />
            </div>
            {!collapsed && (
              <span className="font-bold tracking-tight text-base whitespace-nowrap">
                SoonaPaana <span className="text-[#12B8A6]">AI</span>
              </span>
            )}
          </Link>
          <button
            onClick={() => setCollapsed(!collapsed)}
            className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-700 text-slate-500"
            title="Toggle sidebar"
          >
            {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
          </button>
        </div>

        <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
          {NAV.map(({ to, label, icon: Icon }) => {
            const active = location.pathname === to;
            return (
              <Link
                key={to}
                to={to}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                  active
                    ? 'bg-[#12B8A6]/15 text-[#0F9B8E] dark:text-[#12B8A6] font-semibold'
                    : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                {!collapsed && <span className="truncate">{label}</span>}
                {!collapsed && to === '/notifications' && unreadCount > 0 && (
                  <span className="ml-auto px-1.5 py-0.5 rounded-full bg-rose-500 text-white text-[10px] font-bold">
                    {unreadCount}
                  </span>
                )}
              </Link>
            );
          })}
        </nav>
      </aside>

      {/* Main Column */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Navbar */}
        <header className="h-16 sticky top-0 z-30 bg-white/95 dark:bg-[#1F2937]/95 backdrop-blur border-b border-slate-200 dark:border-slate-700/80 px-4 sm:px-6 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <button onClick={() => setMobileOpen(!mobileOpen)} className="lg:hidden p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-700">
              {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
            <div className="hidden sm:block">
              <p className="text-xs text-slate-500 dark:text-slate-400">Welcome back,</p>
              <p className="text-sm font-bold leading-tight">{user?.name || 'Traveller'}</p>
            </div>
          </div>

          <form onSubmit={handleSearch} className="hidden md:flex items-center flex-1 max-w-md mx-4">
            <div className="relative w-full">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                value={searchQ}
                onChange={(e) => setSearchQ(e.target.value)}
                placeholder="Search destination, attraction, or guide..."
                className="w-full pl-9 pr-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 border border-transparent focus:border-[#12B8A6] focus:outline-none text-sm"
              />
            </div>
          </form>

          <div className="flex items-center gap-2.5">
            <ThemeToggle />

            <Link
              to="/notifications"
              className="relative p-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-[#1F2937] hover:bg-slate-100 dark:hover:bg-slate-700"
              aria-label="Notifications"
            >
              <Bell className="w-4 h-4" />
              {unreadCount > 0 && (
                <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-rose-500 text-white text-[10px] font-bold flex items-center justify-center">
                  {unreadCount}
                </span>
              )}
            </Link>

            <div className="relative">
              <button
                onClick={() => setProfileMenu(!profileMenu)}
                className="flex items-center gap-2 pl-2 pr-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-[#1F2937] hover:bg-slate-100 dark:hover:bg-slate-700"
              >
                <div className="w-7 h-7 rounded-full bg-[#12B8A6] text-white font-bold text-xs flex items-center justify-center">
                  {(user?.name || 'U').slice(0, 1).toUpperCase()}
                </div>
                <span className="hidden sm:inline text-xs font-semibold">{user?.name?.split(' ')[0]}</span>
              </button>

              {profileMenu && (
                <div className="absolute right-0 mt-2 w-48 rounded-xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 shadow-lg py-1.5 z-50">
                  <Link to="/profile" onClick={() => setProfileMenu(false)} className="block px-4 py-2 text-sm hover:bg-slate-100 dark:hover:bg-slate-800">My Profile</Link>
                  <Link to="/settings" onClick={() => setProfileMenu(false)} className="block px-4 py-2 text-sm hover:bg-slate-100 dark:hover:bg-slate-800">Settings</Link>
                  <button onClick={handleLogout} className="w-full text-left px-4 py-2 text-sm text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-900/20 flex items-center gap-2">
                    <LogOut className="w-4 h-4" /> Logout
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Mobile Nav */}
        {mobileOpen && (
          <div className="lg:hidden bg-white dark:bg-[#1F2937] border-b border-slate-200 dark:border-slate-700 p-3 grid grid-cols-2 gap-1.5">
            {NAV.map(({ to, label, icon: Icon }) => (
              <Link
                key={to}
                to={to}
                onClick={() => setMobileOpen(false)}
                className={`flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-medium ${
                  location.pathname === to ? 'bg-[#12B8A6]/15 text-[#12B8A6]' : 'text-slate-600 dark:text-slate-300'
                }`}
              >
                <Icon className="w-4 h-4" /> {label}
              </Link>
            ))}
          </div>
        )}

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}

