import type {
  ChatRequest,
  EvaluateRequest,
  EvaluateResponse,
  TeacherDashboardResponse,
  ChatResponse,
  HealthResponse,
  RecommendRequest,
  RecommendResponse,
  StudentTwin,
} from "./types";

/** Single interface used by both the MSW mock and the real backend. */
export interface KikoApi {
  getHealth(signal?: AbortSignal): Promise<HealthResponse>;
  getTwin(studentId: string, signal?: AbortSignal): Promise<StudentTwin>;
  recommend(body: RecommendRequest, signal?: AbortSignal): Promise<RecommendResponse>;
  chat(body: ChatRequest, signal?: AbortSignal): Promise<ChatResponse>;
  evaluate(body: EvaluateRequest, signal?: AbortSignal): Promise<EvaluateResponse>;
  getTeacherDashboard(signal?: AbortSignal): Promise<TeacherDashboardResponse>;
  resetDemo(signal?: AbortSignal): Promise<{ status: string }>;
}

export type ApiErrorKind = "http" | "timeout" | "network";

export class ApiError extends Error {
  readonly status: number;
  readonly kind: ApiErrorKind;

  constructor(status: number, message: string, kind: ApiErrorKind = "http") {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.kind = kind;
  }
}

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";
export const CHAT_TIMEOUT_MS = Number(import.meta.env.VITE_CHAT_TIMEOUT_MS ?? 8000);

interface RequestOptions {
  method?: "GET" | "POST";
  body?: unknown;
  signal?: AbortSignal;
  timeoutMs?: number;
}

export async function request<T>(path: string, opts: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, signal, timeoutMs } = opts;
  const signals = [signal, timeoutMs ? AbortSignal.timeout(timeoutMs) : undefined].filter(
    (s): s is AbortSignal => s !== undefined,
  );
  try {
    const res = await fetch(`${BASE_URL}${path}`, {
      method,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
      signal: signals.length ? AbortSignal.any(signals) : undefined,
    });
    if (!res.ok) throw new ApiError(res.status, `Request failed: ${path}`);
    return (await res.json()) as T;
  } catch (err) {
    if (err instanceof ApiError) throw err;
    const name = (err as { name?: string } | null)?.name;
    if (name === "TimeoutError") throw new ApiError(408, `Timeout: ${path}`, "timeout");
    if (name === "AbortError") throw err;
    throw new ApiError(0, `Network error: ${path}`, "network");
  }
}

export const api: KikoApi = {
  getHealth: (signal) => request<HealthResponse>("/api/health", { signal }),
  getTwin: (id, signal) =>
    request<StudentTwin>(`/api/twin/${encodeURIComponent(id)}`, { signal }),
  recommend: (body, signal) =>
    request<RecommendResponse>("/api/recommend", { method: "POST", body, signal }),
  chat: (body, signal) =>
    request<ChatResponse>("/api/simulation/chat", {
      method: "POST",
      body,
      signal,
      timeoutMs: CHAT_TIMEOUT_MS,
    }),
  evaluate: (body, signal) =>
    request<EvaluateResponse>("/api/simulation/evaluate", {
      method: "POST",
      body,
      signal,
      timeoutMs: CHAT_TIMEOUT_MS,
    }),
  getTeacherDashboard: (signal) =>
    request<TeacherDashboardResponse>("/api/teacher/dashboard", { signal }),
  resetDemo: (signal) =>
    request<{ status: string }>("/api/demo/reset", { method: "POST", signal }),
};
