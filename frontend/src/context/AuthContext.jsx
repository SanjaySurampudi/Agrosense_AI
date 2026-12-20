import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import api from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const raw = localStorage.getItem('agrosense_user');
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState(() => localStorage.getItem('agrosense_token'));
  const [loading, setLoading] = useState(Boolean(localStorage.getItem('agrosense_token')));

  const persistSession = (accessToken, userData) => {
    localStorage.setItem('agrosense_token', accessToken);
    localStorage.setItem('agrosense_user', JSON.stringify(userData));
    setToken(accessToken);
    setUser(userData);
  };

  const logout = useCallback(() => {
    localStorage.removeItem('agrosense_token');
    localStorage.removeItem('agrosense_user');
    setToken(null);
    setUser(null);
  }, []);

  useEffect(() => {
    let active = true;
    async function verify() {
      if (!token) {
        setLoading(false);
        return;
      }
      try {
        const { data } = await api.get('/api/auth/me');
        if (active) {
          setUser(data);
          localStorage.setItem('agrosense_user', JSON.stringify(data));
        }
      } catch {
        if (active) logout();
      } finally {
        if (active) setLoading(false);
      }
    }
    verify();
    return () => {
      active = false;
    };
  }, [token, logout]);

  const login = async (email, password) => {
    const { data } = await api.post('/api/auth/login', { email, password });
    persistSession(data.access_token, data.user);
    return data.user;
  };

  const register = async (payload) => {
    const { data } = await api.post('/api/auth/register', payload);
    persistSession(data.access_token, data.user);
    return data.user;
  };

  const updateUserSettings = async (payload) => {
    const { data } = await api.put('/api/auth/settings', payload);
    setUser(data);
    localStorage.setItem('agrosense_user', JSON.stringify(data));
    return data;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        isAuthenticated: Boolean(token && user),
        login,
        register,
        logout,
        updateUserSettings,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return ctx;
}
