import React, { createContext, useContext, useEffect, useMemo, useState } from "react";
import { api, tokenStore } from "./api.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [booting, setBooting] = useState(true);

  useEffect(() => {
    const bootstrap = async () => {
      if (!tokenStore.get()) {
        setBooting(false);
        return;
      }
      try {
        setUser(await api.me());
      } catch {
        tokenStore.clear();
        setUser(null);
      } finally {
        setBooting(false);
      }
    };
    bootstrap();

    const onLogout = () => setUser(null);
    window.addEventListener("fmc:logout", onLogout);
    return () => window.removeEventListener("fmc:logout", onLogout);
  }, []);

  const login = async (email, password) => {
    const data = await api.login({ email, password });
    tokenStore.set(data.access_token);
    setUser(data.user);
    return data.user;
  };

  const register = async (fullName, email, password) => {
    const data = await api.register({ full_name: fullName, email, password });
    tokenStore.set(data.access_token);
    setUser(data.user);
    return data.user;
  };

  const logout = () => {
    tokenStore.clear();
    setUser(null);
  };

  const value = useMemo(
    () => ({
      user,
      booting,
      login,
      register,
      logout,
      isAdmin: !!user && (user.role === "admin" || user.role === "staff"),
      isOwner: !!user && user.role === "admin",
    }),
    [user, booting]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside <AuthProvider>");
  return context;
}
