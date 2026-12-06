"use client";
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { authApi, clearSession, hasSession, type User } from "./api-client";

interface AuthCtx {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, name: string) => Promise<void>;
  logout: () => void;
}
const Ctx = createContext<AuthCtx | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!hasSession()) { setLoading(false); return; }
    authApi.me().then(setUser).catch(() => clearSession()).finally(() => setLoading(false));
  }, []);

  const login = useCallback(async (e: string, p: string) => { await authApi.login(e, p); setUser(await authApi.me()); }, []);
  const register = useCallback(async (e: string, p: string, n: string) => { await authApi.register(e, p, n); setUser(await authApi.me()); }, []);
  const logout = useCallback(() => { clearSession(); setUser(null); window.location.href = "/login"; }, []);

  return <Ctx.Provider value={{ user, loading, login, register, logout }}>{children}</Ctx.Provider>;
}

export function useAuth() {
  const c = useContext(Ctx);
  if (!c) throw new Error("useAuth, AuthProvider içinde kullanılmalı");
  return c;
}

export function useRequireAuth() {
  const auth = useAuth();
  const router = useRouter();
  useEffect(() => { if (!auth.loading && !auth.user) router.replace("/login"); }, [auth.loading, auth.user, router]);
  return auth;
}
