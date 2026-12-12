import axios, { AxiosError } from "axios";
import { useAuthStore } from "@/app/store/auth";
import { cleanParams } from "@/lib/utils";

export const API_BASE = `${import.meta.env.VITE_API_BASE_URL ?? ""}/api/v1`;

const XHR = { "X-Requested-With": "XMLHttpRequest" };

/** Every failed request surfaces as this one error type. */
export class ApiError extends Error {
  status;
  code;
  details;
  constructor(message, status, code, details = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
  get fieldErrors() {
    return this.code === "validation_error" && Array.isArray(this.details) ? this.details : [];
  }
}

export function toApiError(error) {
  if (error instanceof ApiError) return error;
  if (error instanceof AxiosError) {
    const body = error.response?.data?.error;
    if (body?.message) {
      return new ApiError(body.message, error.response?.status ?? 0, body.code ?? "error", body.details);
    }
    if (!error.response) return new ApiError("Serverga ulanib bo‘lmadi", 0, "network");
    return new ApiError("Serverda xatolik", error.response.status, "server");
  }
  return new ApiError("Kutilmagan xatolik", 0, "unknown");
}

const bare = axios.create({ baseURL: API_BASE, timeout: 20_000, withCredentials: true });

export const http = axios.create({ baseURL: API_BASE, timeout: 20_000, withCredentials: true });

let refreshing = null;

async function requestRefresh() {
  const { data } = await bare.post("/auth/refresh", null, { headers: XHR });
  useAuthStore.getState().setToken(data.access_token);
  return data.access_token;
}

async function runExclusive() {
  // Web Locks exist only in secure contexts (https, localhost).
  return "locks" in navigator ? await navigator.locks.request("sz-refresh", requestRefresh) : await requestRefresh();
}

/** One refresh at a time: shared inside the tab, and serialized between tabs because the cookie rotates. */
export function refreshAccessToken() {
  refreshing ??= runExclusive().finally(() => {
    refreshing = null;
  });
  return refreshing;
}

export async function login(username, password) {
  try {
    const { data } = await bare.post("/auth/login", { username, password });
    useAuthStore.getState().setToken(data.access_token);
    // The password was just typed: no PIN is asked in this window.
    useAuthStore.getState().setPinOk(true);
  } catch (error) {
    throw toApiError(error);
  }
}

export async function logout() {
  try {
    await bare.post("/auth/logout", null, { headers: XHR });
  } finally {
    useAuthStore.getState().clear();
  }
}

export async function requestResetCode({ email, phone }) {
  try {
    return (await bare.post("/auth/password-reset/request-code", { email, phone })).data;
  } catch (error) {
    throw toApiError(error);
  }
}

export async function confirmResetCode({ email, phone, code, new_password }) {
  try {
    await bare.post("/auth/password-reset/confirm-code", { email, phone, code, new_password });
  } catch (error) {
    throw toApiError(error);
  }
}

export async function confirmPasswordReset(token, newPassword) {
  try {
    await bare.post("/auth/password-reset/confirm", { token, new_password: newPassword });
  } catch (error) {
    throw toApiError(error);
  }
}
http.interceptors.request.use((config) => {
  const token = useAuthStore.getState().token;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});
http.interceptors.response.use(undefined, async (error) => {
  const config = error.config;
  // Five wrong PINs ended the session on purpose: no token refresh, keep the server's message.
  if (error.response?.data?.error?.code === "pin_locked") {
    useAuthStore.getState().clear();
    throw toApiError(error);
  }
  if (error.response?.status === 401 && config && !config.retried) {
    config.retried = true;
    let token;
    try {
      token = await refreshAccessToken();
    } catch (refreshError) {
      const failure = toApiError(refreshError);
      // Only a real refusal ends the session; a network failure must not log the user out.
      if (failure.status === 401 || failure.status === 403) useAuthStore.getState().clear();
      throw failure;
    }
    config.headers.Authorization = `Bearer ${token}`;
    return http.request(config);
  }
  throw toApiError(error);
});

const withKey = (key) => (key ? { headers: { "Idempotency-Key": key } } : {});

export const api = {
  get: async (path, params = {}, signal) => (await http.get(path, { params: cleanParams(params), signal })).data,
  post: async (path, body, idempotencyKey) => (await http.post(path, body, withKey(idempotencyKey))).data,
  put: async (path, body) => (await http.put(path, body)).data,
  patch: async (path, body) => (await http.patch(path, body)).data,
  delete: async (path) => (await http.delete(path)).data,
  blob: async (path, params = {}) => (await http.get(path, { responseType: "blob", params: cleanParams(params) })).data,
};

export const newIdempotencyKey = () => crypto.randomUUID();
