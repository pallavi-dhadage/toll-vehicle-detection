import axios from "axios";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";

export const apiClient = axios.create({
  baseURL: API_BASE,
  timeout: 60000
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("toll_access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export function extractApiError(err) {
  const data = err?.response?.data;
  if (data?.error?.message) return data.error.message;
  if (data?.detail) {
    return typeof data.detail === "string"
      ? data.detail
      : JSON.stringify(data.detail);
  }
  return err?.message || "Unexpected request error";
}

export function buildWsUrl(cameraKey, token) {
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  const host = import.meta.env.VITE_WS_HOST || window.location.host;
  return `${proto}//${host}/api/v1/ws/streams/${encodeURIComponent(
    cameraKey
  )}?token=${encodeURIComponent(token)}`;
}
