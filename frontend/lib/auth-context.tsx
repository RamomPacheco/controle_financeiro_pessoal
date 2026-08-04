"use client";

import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";

import { authApi, setAccessToken as setApiClientToken } from "@/lib/api-client";

type AuthStatus = "loading" | "authenticated" | "unauthenticated";

interface AuthContextValue {
  status: AuthStatus;
  username: string | null;
  login: (username: string, password: string) => Promise<{ ok: true } | { ok: false; message: string }>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [status, setStatus] = useState<AuthStatus>("loading");
  const [username, setUsername] = useState<string | null>(null);
  const attemptedRefresh = useRef(false);

  const applyToken = useCallback((token: string | null) => {
    setApiClientToken(token);
  }, []);

  useEffect(() => {
    if (attemptedRefresh.current) return;
    attemptedRefresh.current = true;

    authApi
      .refresh()
      .then(async ({ access }) => {
        applyToken(access);
        const me = await authApi.me();
        setUsername(me.username);
        setStatus("authenticated");
      })
      .catch(() => {
        applyToken(null);
        setStatus("unauthenticated");
      });
  }, [applyToken]);

  const login = useCallback(
    async (u: string, password: string) => {
      try {
        const { access } = await authApi.login(u, password);
        applyToken(access);
        const me = await authApi.me();
        setUsername(me.username);
        setStatus("authenticated");
        return { ok: true as const };
      } catch (err) {
        const message = err instanceof Error ? err.message : "Erro ao entrar.";
        return { ok: false as const, message };
      }
    },
    [applyToken],
  );

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } finally {
      applyToken(null);
      setUsername(null);
      setStatus("unauthenticated");
    }
  }, [applyToken]);

  useEffect(() => {
    // Disparado pelo api-client quando uma chamada autenticada leva 401 e o
    // refresh silencioso também falha (sessão expirou enquanto navegava).
    function handleUnauthenticated() {
      setUsername(null);
      setStatus("unauthenticated");
    }
    window.addEventListener("auth:unauthenticated", handleUnauthenticated);
    return () => window.removeEventListener("auth:unauthenticated", handleUnauthenticated);
  }, []);

  return <AuthContext.Provider value={{ status, username, login, logout }}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth deve ser usado dentro de <AuthProvider>");
  return ctx;
}
