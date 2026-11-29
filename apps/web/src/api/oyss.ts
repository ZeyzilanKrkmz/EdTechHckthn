// OYSS calls (contract 2.1). Separate from client.ts because uploads send multipart bodies and
// these screens show the server's own message to the teacher.
import { ApiError } from "./client";
import type {
  ClassOutcomesResponse,
  ErrorResponse,
  ExamConfirmResponse,
  ExamPreviewResponse,
  StudentOutcomesResponse,
} from "./types";

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";
const TIMEOUT_MS = 60_000;

async function send<T>(path: string, init: RequestInit = {}): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${BASE_URL}${path}`, {
      ...init,
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
  } catch (err) {
    if ((err as { name?: string } | null)?.name === "TimeoutError") {
      throw new ApiError(408, "Sunucu zamanında yanıt vermedi.", "timeout");
    }
    throw new ApiError(0, "Sunucuya ulaşılamadı. Bağlantıyı kontrol edin.", "network");
  }
  if (!res.ok) {
    const detail = (await res.json().catch(() => null)) as ErrorResponse | null;
    throw new ApiError(res.status, detail?.error?.message ?? "İstek tamamlanamadı.");
  }
  return (await res.json()) as T;
}

// No Content-Type header: the browser sets the multipart boundary itself.
const upload = <T>(path: string, body: FormData) => send<T>(path, { method: "POST", body });

function form(classId: string, files: readonly File[]): FormData {
  const body = new FormData();
  body.append("class_id", classId);
  for (const file of files) body.append("files", file, file.name);
  return body;
}

export const oyssApi = {
  studentOutcomes: (studentId: string) =>
    send<StudentOutcomesResponse>(`/api/teacher/students/${encodeURIComponent(studentId)}/outcomes`),
  classOutcomes: (classId: string, threshold: number) =>
    send<ClassOutcomesResponse>(
      `/api/teacher/classes/${encodeURIComponent(classId)}/outcomes?threshold=${threshold}`,
    ),
  preview: (classId: string, files: readonly File[]) =>
    upload<ExamPreviewResponse>("/api/teacher/exams/preview", form(classId, files)),
  /** The same files are re-sent with the preview's hashes, in the same order. */
  confirm: (classId: string, items: readonly { file: File; sha256: string }[]) => {
    const body = form(classId, items.map((item) => item.file));
    for (const item of items) body.append("sha256", item.sha256);
    return upload<ExamConfirmResponse>("/api/teacher/exams/confirm", body);
  },
};
