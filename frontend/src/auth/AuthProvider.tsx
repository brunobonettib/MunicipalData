/* eslint-disable react-refresh/only-export-components */
import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { api, getAccessToken, setAccessToken } from "../lib/api";
import type { User } from "../lib/types";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login(email: string, password: string): Promise<void>;
  logout(): Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(() => Boolean(getAccessToken()));

  useEffect(() => {
    if (!getAccessToken()) return;
    api<User>("/api/v1/auth/me")
      .then(setUser)
      .catch(() => setAccessToken(null))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    const unauthorized = () => setUser(null);
    window.addEventListener("municipaldata:unauthorized", unauthorized);
    return () => window.removeEventListener("municipaldata:unauthorized", unauthorized);
  }, []);

  const value = useMemo<AuthContextValue>(() => ({
    user,
    loading,
    async login(email, password) {
      const token = await api<{ access_token: string }>("/api/v1/auth/login", {
        method: "POST", body: JSON.stringify({ email, password })
      });
      setAccessToken(token.access_token);
      setUser(await api<User>("/api/v1/auth/me"));
    },
    async logout() {
      try { await api<void>("/api/v1/auth/logout", { method: "POST" }); } finally {
        setAccessToken(null); setUser(null);
      }
    }
  }), [user, loading]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside AuthProvider");
  return value;
}
