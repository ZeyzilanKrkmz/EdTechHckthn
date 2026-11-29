import type { PerformanceType, SimState } from "../../api/types";

export interface StoredChatMessage {
  id: number;
  role: "student" | "kiko";
  text: string;
}

/** Everything needed to continue a conversation after a reload or a visit to another portal. */
export interface StoredChatSession {
  sessionId: string | null;
  messages: StoredChatMessage[];
  state: SimState;
  performance: PerformanceType;
  fallbackUsed: boolean;
  /** The evidence was created: the closing screen is shown again instead of the question. */
  completed: boolean;
  scoreChange: { before: number | null; after: number } | null;
  /** From the created evidence (`misconception_resolved`); absent in sessions saved before this field existed. */
  resolved?: boolean | null;
  /** `evidence.student_quote` of the created evidence; absent in older sessions. */
  evidenceQuote?: string | null;
}

const key = (studentId: string): string => `kiko:chat:v1:${studentId}`;

/** sessionStorage: the conversation belongs to this tab's visit and never outlives it. */
export function loadChatSession(studentId: string): StoredChatSession | null {
  try {
    const raw = window.sessionStorage.getItem(key(studentId));
    if (!raw) return null;
    const parsed = JSON.parse(raw) as StoredChatSession;
    return Array.isArray(parsed.messages) ? parsed : null;
  } catch {
    return null;
  }
}

export function saveChatSession(studentId: string, session: StoredChatSession): void {
  try {
    window.sessionStorage.setItem(key(studentId), JSON.stringify(session));
  } catch {
    // storage blocked or full: the conversation simply is not restored later
  }
}

/** Called by the demo reset so the next visit starts a fresh conversation. */
export function clearChatSession(studentId: string): void {
  try {
    window.sessionStorage.removeItem(key(studentId));
  } catch {
    // nothing stored, nothing to clear
  }
}
