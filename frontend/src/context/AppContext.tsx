import React, { createContext, useContext, useState, useCallback } from 'react';
import type { ReactNode } from 'react';
import type { UserOut, Token, Language } from '../types';
import { loginDemo, login } from '../api/client';

interface AppContextType {
  user: UserOut | null;
  token: string | null;
  lang: Language;
  setLang: (l: Language) => void;
  doLoginDemo: (role: 'patient' | 'admin') => Promise<void>;
  doLogin: (email: string, password: string) => Promise<void>;
  doLogout: () => void;
  isLoading: boolean;
  error: string | null;
  clearError: () => void;
}

const AppContext = createContext<AppContextType | null>(null);

export function AppProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserOut | null>(() => {
    try { return JSON.parse(localStorage.getItem('mg_user') || 'null'); } catch { return null; }
  });
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('mg_token'));
  const [lang, setLangState] = useState<Language>(() => (localStorage.getItem('mg_lang') as Language) || 'ar');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const persistAuth = (tokenData: Token) => {
    localStorage.setItem('mg_token', tokenData.access_token);
    localStorage.setItem('mg_user', JSON.stringify(tokenData.user));
    setToken(tokenData.access_token);
    setUser(tokenData.user);
  };

  const doLoginDemo = useCallback(async (role: 'patient' | 'admin') => {
    setIsLoading(true); setError(null);
    try { persistAuth(await loginDemo(role)); }
    catch (e: unknown) { setError((e as Error).message); }
    finally { setIsLoading(false); }
  }, []);

  const doLogin = useCallback(async (email: string, password: string) => {
    setIsLoading(true); setError(null);
    try { persistAuth(await login(email, password)); }
    catch (e: unknown) { setError((e as Error).message); }
    finally { setIsLoading(false); }
  }, []);

  const doLogout = useCallback(() => {
    localStorage.removeItem('mg_token');
    localStorage.removeItem('mg_user');
    setUser(null); setToken(null);
  }, []);

  const setLang = useCallback((l: Language) => {
    localStorage.setItem('mg_lang', l);
    setLangState(l);
  }, []);

  const clearError = useCallback(() => setError(null), []);

  return (
    <AppContext.Provider value={{ user, token, lang, setLang, doLoginDemo, doLogin, doLogout, isLoading, error, clearError }}>
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error('useApp must be used within AppProvider');
  return ctx;
}
