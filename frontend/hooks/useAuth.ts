"use client";

import { useEffect, useState } from "react";
import { clearToken, getToken, login as loginRequest, logout as logoutRequest } from "@/lib/auth";

type AuthUser = {
  name: string;
  role: "analyst" | "supervisor" | "compliance" | "admin";
};

function decodeJwtPayload(token: string): Record<string, unknown> | null {
  try {
    const payload = token.split(".")[1];
    if (!payload) return null;
    return JSON.parse(atob(payload));
  } catch {
    return null;
  }
}

export function useAuth() {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const token = getToken();
    if (!token) {
      setUser(null);
      setIsLoading(false);
      return;
    }

    const payload = decodeJwtPayload(token);
    setUser({
      name: String(payload?.email ?? "Analyst"),
      role: (payload?.role as AuthUser["role"]) ?? "analyst",
    });
    setIsLoading(false);
  }, []);

  const login = async (email: string, password: string) => {
    await loginRequest(email, password);
    setUser({ name: email, role: "analyst" });
  };

  const logout = async () => {
    await logoutRequest();
    clearToken();
    setUser(null);
  };

  return { user, isLoading, login, logout };
}
