import React, { createContext, useContext, useEffect, useState } from 'react';
import { api } from '../services/api';
import { useAuth } from './AuthContext';

const TripContext = createContext(null);

export function TripProvider({ children }) {
  const { user } = useAuth();
  const [trips, setTrips] = useState([]);
  const [activeTripId, setActiveTripId] = useState(null);
  const [bookings, setBookings] = useState([]);
  const [notifications, setNotifications] = useState([]);

  const refreshAll = async () => {
    if (!user) {
      setTrips([]);
      setBookings([]);
      setNotifications([]);
      return;
    }
    try {
      const [tList, bList, nList] = await Promise.all([
        api.listTrips(),
        api.listBookings(),
        api.listNotifications(),
      ]);
      setTrips(tList);
      setBookings(bList);
      setNotifications(nList);
      if (tList.length && (!activeTripId || !tList.some((t) => t.id === activeTripId))) {
        const upcoming = tList.find((t) => t.status === 'upcoming' || t.status === 'ongoing') || tList[0];
        setActiveTripId(upcoming.id);
      }
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    refreshAll();
  }, [user]);

  const activeTrip = trips.find((t) => t.id === activeTripId) || trips[0] || null;

  return (
    <TripContext.Provider
      value={{
        trips,
        activeTrip,
        setActiveTripId,
        bookings,
        notifications,
        refreshAll,
      }}
    >
      {children}
    </TripContext.Provider>
  );
}

export const useTrips = () => useContext(TripContext);

