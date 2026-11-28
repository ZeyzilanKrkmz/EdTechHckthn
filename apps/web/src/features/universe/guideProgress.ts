import { useSyncExternalStore } from "react";
import { GUIDE_STEPS } from "./guide";

/**
 * Client-side progress of the guided path: contentId -> number of finished steps (0..3).
 * Assisted progress only. CROSS_TEAM_REQUEST: a real endpoint should store it, so the teacher can see silver seals.
 */
export type GuideProgress = Readonly<Record<string, number>>;

const KEY = "kiko.guide.v1";
const TOTAL = GUIDE_STEPS.length;

function read(): GuideProgress {
  try {
    const raw = window.localStorage.getItem(KEY);
    const parsed: unknown = raw ? JSON.parse(raw) : {};
    if (typeof parsed !== "object" || parsed === null) return {};
    return Object.fromEntries(
      Object.entries(parsed as Record<string, unknown>).filter(
        ([, v]) => typeof v === "number" && v >= 0 && v <= TOTAL,
      ),
    ) as GuideProgress;
  } catch {
    return {};
  }
}

let current: GuideProgress = read();
const listeners = new Set<() => void>();

function write(next: GuideProgress): void {
  current = next;
  try {
    window.localStorage.setItem(KEY, JSON.stringify(next));
  } catch {
    // Private mode or full storage: progress still works for this session.
  }
  listeners.forEach((l) => l());
}

/** Never goes backwards and never exceeds the last step. */
export function setGuideSteps(contentId: string, steps: number): void {
  const clamped = Math.min(Math.max(Math.trunc(steps), 0), TOTAL);
  if (clamped <= (current[contentId] ?? 0)) return;
  write({ ...current, [contentId]: clamped });
}

export function resetGuideProgress(): void {
  write({});
}

export function isGuideDone(progress: GuideProgress): boolean {
  return Object.values(progress).some((n) => n >= TOTAL);
}

export function useGuideProgress(): GuideProgress {
  return useSyncExternalStore(
    (cb) => {
      listeners.add(cb);
      return () => listeners.delete(cb);
    },
    () => current,
    () => ({}),
  );
}
