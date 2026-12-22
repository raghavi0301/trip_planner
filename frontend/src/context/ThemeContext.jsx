import React, { createContext, useContext, useEffect, useState } from 'react';
import { api, getToken } from '../services/api';

const ThemeContext = createContext(null);

export function ThemeProvider({ children }) {
  const [theme, setThemeState] = useState(() => localStorage.getItem('tm_theme') || 'light');

  useEffect(() => {
    const root = document.documentElement;
    if (theme === 'dark') {
      root.classList.add('dark');
    } else {
      root.classList.remove('dark');
    }
    localStorage.setItem('tm_theme', theme);
  }, [theme]);

  const setTheme = async (nextTheme) => {
    setThemeState(nextTheme);
    if (getToken()) {
      try {
        await api.updateProfile({ theme: nextTheme });
      } catch {
        // ignore offline
      }
    }
  };

  const toggleTheme = () => setTheme(theme === 'dark' ? 'light' : 'dark');

  return (
    <ThemeContext.Provider value={{ theme, setTheme, toggleTheme }}>
      {children}
    </ThemeContext.Provider>
  );
}

export const useTheme = () => useContext(ThemeContext);

