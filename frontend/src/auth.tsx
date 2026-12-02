// Who is logged in. Wrap the app in <AuthProvider>, then call useAuth() anywhere.

import { createContext, ReactNode, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api, AuthResponse, clearToken, getToken, setToken, User } from "./api";

interface AuthState {
  user: User | null;
  loading: boolean; // true while we check a saved token at startup
  login: (email: string, password: string) => Promise<User>;
  signup: (name: string, email: string, password: string) => Promise<User>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const logout = useCallback(() => {
    clearToken();
    setUser(null);
  }, []);

  const refreshUser = useCallback(async () => {
    setUser(await api.me());
  }, []);

  // On first load: if a token was saved earlier, check that it still works.
  useEffect(() => {
    if (!getToken()) {
      setLoading(false);
      return;
    }
    api
      .me()
      .then(setUser)
      .catch(() => clearToken())
      .finally(() => setLoading(false));
  }, []);

  // api.ts fires this event when the backend rejects our token.
  useEffect(() => {
    const onLogout = () => setUser(null);
    window.addEventListener("mintly:logout", onLogout);
    return () => window.removeEventListener("mintly:logout", onLogout);
  }, []);

  const value = useMemo<AuthState>(() => {
    const accept = (response: AuthResponse) => {
      setToken(response.access_token);
      setUser(response.user);
      return response.user;
    };
    return {
      user,
      loading,
      login: async (email, password) => accept(await api.login(email, password)),
      signup: async (name, email, password) => accept(await api.signup(name, email, password)),
      logout,
      refreshUser,
    };
  }, [user, loading, logout, refreshUser]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside <AuthProvider>");
  return context;
}
