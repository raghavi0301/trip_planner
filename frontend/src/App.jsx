import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { ThemeProvider } from './context/ThemeContext';
import { AuthProvider } from './context/AuthContext';
import { TripProvider } from './context/TripContext';
import ProtectedRoute from './components/ProtectedRoute';
import AppLayout from './components/AppLayout';

import Landing from './pages/Landing';
import Login from './pages/Login';
import Register from './pages/Register';
import Dashboard from './pages/Dashboard';
import TripPlanner from './pages/TripPlanner';
import Itinerary from './pages/Itinerary';
import Explore from './pages/Explore';
import Expenses from './pages/Expenses';
import Bookings from './pages/Bookings';
import Notifications from './pages/Notifications';
import Assistant from './pages/Assistant';
import Profile from './pages/Profile';
import Settings from './pages/Settings';

function ProtectedPage({ children }) {
  return (
    <ProtectedRoute>
      <AppLayout>{children}</AppLayout>
    </ProtectedRoute>
  );
}

export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <TripProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/" element={<Landing />} />
              <Route path="/login" element={<Login />} />
              <Route path="/register" element={<Register />} />
              <Route path="/dashboard" element={<ProtectedPage><Dashboard /></ProtectedPage>} />
              <Route path="/planner" element={<ProtectedPage><TripPlanner /></ProtectedPage>} />
              <Route path="/itinerary" element={<ProtectedPage><Itinerary /></ProtectedPage>} />
              <Route path="/explore" element={<ProtectedPage><Explore /></ProtectedPage>} />
              <Route path="/expenses" element={<ProtectedPage><Expenses /></ProtectedPage>} />
              <Route path="/bookings" element={<ProtectedPage><Bookings /></ProtectedPage>} />
              <Route path="/notifications" element={<ProtectedPage><Notifications /></ProtectedPage>} />
              <Route path="/assistant" element={<ProtectedPage><Assistant /></ProtectedPage>} />
              <Route path="/profile" element={<ProtectedPage><Profile /></ProtectedPage>} />
              <Route path="/settings" element={<ProtectedPage><Settings /></ProtectedPage>} />
            </Routes>
          </BrowserRouter>
        </TripProvider>
      </AuthProvider>
    </ThemeProvider>
  );
}

