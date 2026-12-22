const BASE_URL = import.meta.env.VITE_API_BASE_URL || '';

export function getToken() {
  return localStorage.getItem('tm_token') || '';
}

async function request(path, options = {}) {
  const token = getToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };
  const res = await fetch(`${BASE_URL}${path}`, { ...options, headers });
  if (!res.ok) {
    const txt = await res.text();
    let msg = `Request failed (${res.status})`;
    try {
      const parsed = JSON.parse(txt);
      msg = parsed.detail || msg;
    } catch {
      if (txt) msg = txt;
    }
    throw new Error(msg);
  }
  return res.json();
}

export const api = {
  health: () => request('/api/health'),

  // Auth
  register: (payload) => request('/api/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  login: (payload) => request('/api/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  logout: () => request('/api/auth/logout', { method: 'POST' }),
  me: () => request('/api/auth/me'),
  forgotPassword: (email) => request('/api/auth/forgot-password', { method: 'POST', body: JSON.stringify({ email }) }),
  resetPassword: (payload) => request('/api/auth/reset-password', { method: 'POST', body: JSON.stringify(payload) }),
  changePassword: (payload) => request('/api/auth/change-password', { method: 'POST', body: JSON.stringify(payload) }),

  // Profile & Preferences
  getProfile: () => request('/api/users/profile'),
  updateProfile: (payload) => request('/api/users/profile', { method: 'PUT', body: JSON.stringify(payload) }),
  updatePreferences: (payload) => request('/api/users/preferences', { method: 'PUT', body: JSON.stringify(payload) }),

  // Trips & Itinerary
  listTrips: () => request('/api/trips'),
  createTrip: (payload) => request('/api/trips', { method: 'POST', body: JSON.stringify(payload) }),
  getTrip: (id) => request(`/api/trips/${id}`),
  updateTrip: (id, payload) => request(`/api/trips/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteTrip: (id) => request(`/api/trips/${id}`, { method: 'DELETE' }),
  addActivity: (tripId, payload) => request(`/api/trips/${tripId}/itinerary`, { method: 'POST', body: JSON.stringify(payload) }),
  updateActivity: (actId, payload) => request(`/api/itinerary/${actId}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteActivity: (actId) => request(`/api/itinerary/${actId}`, { method: 'DELETE' }),
  optimizeItinerary: (payload) => request('/api/itinerary/optimize', { method: 'POST', body: JSON.stringify(payload) }),

  // Bookings
  searchBookingOptions: (origin, destination, travellers = 1, nights = 2) =>
    request(`/api/bookings/search-options?origin=${encodeURIComponent(origin)}&destination=${encodeURIComponent(destination)}&travellers=${travellers}&nights=${nights}`),
  listBookings: () => request('/api/bookings'),
  createBooking: (payload) => request('/api/bookings', { method: 'POST', body: JSON.stringify(payload) }),
  updateBooking: (id, payload) => request(`/api/bookings/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteBooking: (id) => request(`/api/bookings/${id}`, { method: 'DELETE' }),

  // Notifications
  listNotifications: () => request('/api/notifications'),
  markNotificationRead: (id) => request(`/api/notifications/${id}/read`, { method: 'PUT' }),
  markAllNotificationsRead: () => request('/api/notifications/read-all', { method: 'PUT' }),
  deleteNotification: (id) => request(`/api/notifications/${id}`, { method: 'DELETE' }),

  // Expenses
  listExpenses: (tripId) => request(`/api/expenses${tripId ? `?trip_id=${tripId}` : ''}`),
  createExpense: (payload) => request('/api/expenses', { method: 'POST', body: JSON.stringify(payload) }),
  updateExpense: (id, payload) => request(`/api/expenses/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteExpense: (id) => request(`/api/expenses/${id}`, { method: 'DELETE' }),
  getExpenseSummary: (tripId) => request(`/api/expenses/summary${tripId ? `?trip_id=${tripId}` : ''}`),

  // Services
  getWeather: (destination, simulateRain = false) =>
    request(`/api/weather?destination=${encodeURIComponent(destination)}&simulate_rain=${simulateRain}`),
  convertCurrency: (amount, from_currency, to_currency = 'INR') =>
    request('/api/currency/convert', { method: 'POST', body: JSON.stringify({ amount: Number(amount), from_currency, to_currency }) }),
  getPlaces: (destination, interest = '') =>
    request(`/api/places?destination=${encodeURIComponent(destination)}${interest ? `&interest=${encodeURIComponent(interest)}` : ''}`),
  computeRoute: (payload) => request('/api/maps/route', { method: 'POST', body: JSON.stringify(payload) }),
  agentChat: (payload) => request('/api/agent/chat', { method: 'POST', body: JSON.stringify(payload) }),
};

