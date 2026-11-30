import type { ApiErrorPayload } from "./types";

const API_BASE = import.meta.env.VITE_API_URL ?? "";
let accessToken: string | null = localStorage.getItem("municipaldata.token");

export class ApiError extends Error {
  constructor(public status: number, public payload: ApiErrorPayload) {
    super(payload.message);
  }
}

export function setAccessToken(token: string | null) {
  accessToken = token;
  if (token) localStorage.setItem("municipaldata.token", token);
  else localStorage.removeItem("municipaldata.token");
}

export function getAccessToken() { return accessToken; }

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (!(init.body instanceof FormData) && init.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
  const response = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!response.ok) {
    let payload: ApiErrorPayload = { code: "http_error", message: "Não foi possível concluir a operação." };
    try { payload = await response.json() as ApiErrorPayload; } catch { /* response had no JSON body */ }
    if (response.status === 401 && path !== "/api/v1/auth/login") {
      setAccessToken(null);
      window.dispatchEvent(new Event("municipaldata:unauthorized"));
    }
    throw new ApiError(response.status, payload);
  }
  if (response.status === 204) return undefined as T;
  const contentType = response.headers.get("content-type") ?? "";
  if (contentType.includes("application/json")) return response.json() as Promise<T>;
  return response.blob() as Promise<T>;
}

export function queryString(params: Record<string, string | number | undefined | null>) {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") search.set(key, String(value));
  });
  const serialized = search.toString();
  return serialized ? `?${serialized}` : "";
}
