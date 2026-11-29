import { useCallback, useSyncExternalStore } from "react";

/**
 * Kiko's first-visit introduction.
 *
 * State is kept per student in localStorage (there is no backend field for it yet). The key carries a
 * version: when the text or design changes in a meaningful way, bump WELCOME_VERSION and every student
 * sees the introduction once more. "reopen" (the profile menu's "Kiko'yu tanı") shows it on demand
 * without touching the stored "seen" flag.
 */
export const WELCOME_VERSION = "v1";

export const welcomeKey = (studentId: string): string => `kiko:welcome:${WELCOME_VERSION}:${studentId}`;

const listeners = new Set<() => void>();
/** Students whose introduction was reopened manually in this tab. */
const reopened = new Set<string>();

function emit() {
  listeners.forEach((l) => l());
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  window.addEventListener("storage", listener);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", listener);
  };
}

function hasSeen(studentId: string): boolean {
  try {
    return window.localStorage.getItem(welcomeKey(studentId)) === "seen";
  } catch {
    // storage blocked (private mode): treat as seen so the bubble never nags on every page load
    return true;
  }
}

export interface KikoWelcomeApi {
  /** True while the bubble should be on screen. */
  open: boolean;
  /** The student has not seen this version yet (drives the delayed automatic opening). */
  unseen: boolean;
  dismiss: () => void;
  reopen: () => void;
}

export function useKikoWelcome(studentId: string): KikoWelcomeApi {
  const unseen = useSyncExternalStore(subscribe, () => !hasSeen(studentId), () => false);
  const wasReopened = useSyncExternalStore(subscribe, () => reopened.has(studentId), () => false);

  const dismiss = useCallback(() => {
    try {
      window.localStorage.setItem(welcomeKey(studentId), "seen");
    } catch {
      /* storage blocked: the in-memory reopened flag below still closes the bubble */
    }
    reopened.delete(studentId);
    emit();
  }, [studentId]);

  const reopen = useCallback(() => {
    reopened.add(studentId);
    emit();
  }, [studentId]);

  return { open: wasReopened, unseen, dismiss, reopen };
}

/** For the profile menu, which lives outside the component that renders the bubble. */
export function reopenKikoWelcome(studentId: string): void {
  reopened.add(studentId);
  emit();
}
