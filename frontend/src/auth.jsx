import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { api, ApiError } from "./api";

const TOKEN_KEY = "taskflow_token";
const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_KEY));
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let cancelled = false;
    async function loadUser() {
      if (!token) {
        setUser(null);
        setReady(true);
        return;
      }
      try {
        const me = await api("/api/v1/auth/me", { token });
        if (!cancelled) {
          setUser(me);
        }
      } catch (error) {
        if (!cancelled && error instanceof ApiError && error.status === 401) {
          localStorage.removeItem(TOKEN_KEY);
          setToken(null);
          setUser(null);
        }
      } finally {
        if (!cancelled) {
          setReady(true);
        }
      }
    }
    setReady(false);
    loadUser();
    return () => {
      cancelled = true;
    };
  }, [token]);

  const value = useMemo(
    () => ({
      token,
      user,
      ready,
      async login(email, password) {
        const result = await api("/api/v1/auth/login", {
          method: "POST",
          body: { email, password },
        });
        localStorage.setItem(TOKEN_KEY, result.access_token);
        setToken(result.access_token);
      },
      async register(fullName, email, password) {
        await api("/api/v1/auth/register", {
          method: "POST",
          body: { full_name: fullName, email, password },
        });
        const result = await api("/api/v1/auth/login", {
          method: "POST",
          body: { email, password },
        });
        localStorage.setItem(TOKEN_KEY, result.access_token);
        setToken(result.access_token);
      },
      logout() {
        localStorage.removeItem(TOKEN_KEY);
        setToken(null);
        setUser(null);
      },
    }),
    [token, user, ready],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return context;
}
