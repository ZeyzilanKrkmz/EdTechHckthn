import type { HealthResponse, StudentTwin } from "./types";

/** Single interface used by both the MSW mock and the real backend. */
export interface KikoApi {
  getHealth(signal?: AbortSignal): Promise<HealthResponse>;
  getTwin(studentId: string, signal?: AbortSignal): Promise<StudentTwin>;
}

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";

async function request<T>(path: string, signal?: AbortSignal): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, { signal });
  if (!res.ok) throw new ApiError(res.status, `Request failed: ${path}`);
  return (await res.json()) as T;
}

export const api: KikoApi = {
  getHealth: (signal) => request<HealthResponse>("/api/health", signal),
  getTwin: (id, signal) =>
    request<StudentTwin>(`/api/twin/${encodeURIComponent(id)}`, signal),
};
