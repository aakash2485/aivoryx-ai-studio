"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { apiFetch, clearStoredTokens, getStoredToken, setStoredTokens } from "@/lib/api";
import type { User } from "@/types";

interface AuthCtx {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (payload: Record<string, any>) => Promise<{ user: User; message?: string }>;
  logout: () => Promise<void>;
  refreshMe: () => Promise<void>;
  dashboardPath: (u?: User | null) => string;
}

const AuthContext = createContext<AuthCtx>({
  user: null,
  loading: true,
  login: async () => {
    throw new Error("AuthProvider missing");
  },
  register: async () => {
    throw new Error("AuthProvider missing");
  },
  logout: async () => {},
  refreshMe: async () => {},
  dashboardPath: () => "/login",
});

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const dashboardPath = (u: User | null = user) => {
    if (!u) return "/login";
    if (u.role === "super_admin") return "/dashboard/admin";
    if (u.role === "employee") return "/dashboard/employee";
    return "/dashboard/client";
  };

  const refreshMe = async () => {
    if (!getStoredToken()) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await apiFetch<User>("/auth/me");
      setUser(me);
    } catch {
      clearStoredTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshMe();
  }, []);

  const login = async (email: string, password: string) => {
    const data = await apiFetch("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }, false);
    setStoredTokens(data.access_token, data.refresh_token);
    setUser(data.user);
    return data.user as User;
  };

  const register = async (payload: Record<string, any>) => {
    const data = await apiFetch("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }, false);
    setStoredTokens(data.access_token, data.refresh_token);
    setUser(data.user);
    return { user: data.user as User, message: data.email_verification?.message };
  };

  const logout = async () => {
    const rt = typeof window !== "undefined" ? localStorage.getItem("aivoryx_refresh_token") : null;
    if (rt) {
      try {
        await apiFetch("/auth/logout", { method: "POST", body: JSON.stringify({ refresh_token: rt }) }, false);
      } catch {
        // Ignore network errors during logout
      }
    }
    clearStoredTokens();
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshMe, dashboardPath }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
