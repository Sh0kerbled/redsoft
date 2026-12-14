import axios from "axios";
import { auth, setTokens, clearAuth } from "@/auth";

// Relative base URL: in dev the Vite proxy forwards /accounts and /payments to
// Django; in production serve the API from the same origin (or set VITE_API_URL).
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "",
  timeout: 15000,
});

api.interceptors.request.use((config) => {
  if (auth.access) config.headers.Authorization = `Bearer ${auth.access}`;
  return config;
});

// On a 401, try one refresh with the refresh token, then replay the request.
// Concurrent 401s share the same in-flight refresh.
let refreshing = null;

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    // Login/register/refresh failures are real errors, not expired tokens.
    const isAuthCall = /^\/accounts\/(login|register|token)\//.test(
      original?.url || "",
    );
    if (
      error.response?.status !== 401 ||
      !auth.refresh ||
      original._retried ||
      isAuthCall
    ) {
      return Promise.reject(error);
    }

    original._retried = true;
    try {
      refreshing ??= axios
        .post(`${api.defaults.baseURL}/accounts/token/refresh/`, {
          refresh: auth.refresh,
        })
        .finally(() => (refreshing = null));
      const { data } = await refreshing;
      setTokens(data);
      original.headers.Authorization = `Bearer ${data.access}`;
      return api(original);
    } catch {
      clearAuth();
      return Promise.reject(error);
    }
  },
);

/** First human-readable message from a DRF error response. */
export function errorMessage(error, fallback = "Something went wrong.") {
  const data = error?.response?.data;
  if (!error?.response) return "Network error. Please check your connection.";
  if (!data || typeof data !== "object") return fallback;
  if (data.detail) return data.detail;
  if (data.error) return data.error;
  const first = Object.values(data)[0];
  return (Array.isArray(first) ? first[0] : first) || fallback;
}

export default api;
