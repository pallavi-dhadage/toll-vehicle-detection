import React, { createContext, useContext, useEffect, useState } from "react";
import { apiClient, extractApiError } from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadProfile = async () => {
    const token = localStorage.getItem("toll_access_token");
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const res = await apiClient.get("/auth/me");
      setUser(res.data);
    } catch {
      localStorage.removeItem("toll_access_token");
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProfile();
  }, []);

  const login = async (username, password) => {
    try {
      const res = await apiClient.post("/auth/login", { username, password });
      localStorage.setItem("toll_access_token", res.data.access_token);
      await loadProfile();
      return { ok: true };
    } catch (err) {
      return { ok: false, error: extractApiError(err) };
    }
  };

  const signup = async (username, email, password) => {
    try {
      await apiClient.post("/auth/signup", { username, email, password });
      return await login(username, password);
    } catch (err) {
      return { ok: false, error: extractApiError(err) };
    }
  };

  const logout = () => {
    localStorage.removeItem("toll_access_token");
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, signup, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
