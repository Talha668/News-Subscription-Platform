import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import type { AuthResponse, User } from '../api/types';
import { AUTH_CHANGED, tokenStore } from '../api/client';

interface AuthState {
  user: User | null;
  isLoggedIn: boolean;
  login: (data: AuthResponse) => void;
  setUser: (user: User) => void;
  logout: () => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  // Re-read localStorage on mount and whenever the session changes from
  // outside React (e.g. a failed token refresh cleared it).
  const read = useCallback(() => tokenStore.user, []);
  const [user, setUserState] = useState<User | null>(read);

  useEffect(() => {
    const sync = () => setUserState(tokenStore.user);
    window.addEventListener(AUTH_CHANGED, sync);
    window.addEventListener('storage', sync);
    return () => {
      window.removeEventListener(AUTH_CHANGED, sync);
      window.removeEventListener('storage', sync);
    };
  }, []);

  const login = useCallback((data: AuthResponse) => {
    tokenStore.save(data);
    setUserState(data.user);
  }, []);

  const setUser = useCallback((u: User) => {
    tokenStore.setUser(u);
    setUserState(u);
  }, []);

  const logout = useCallback(() => {
    tokenStore.clear();
    setUserState(null);
  }, []);

  return (
    <AuthContext.Provider value={{
      user,
      isLoggedIn: user !== null && tokenStore.access !== null,
      login,
      setUser,
      logout,
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>');
  return ctx;
}
