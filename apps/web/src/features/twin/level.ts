import type { StudentTwin } from "../../api/types";
import { masteryOf } from "./mastery";

export interface ExplorerLevel {
  /** Title shown on the profile ("Derin Deniz Kaşifi"). */
  title: string;
  /** 1-based level number. */
  level: number;
  /** Independent score 0..100: only solving alone moves it. */
  progress: number;
}

/**
 * Level table, highest first. Derived from the independent score only, so guidance never inflates the title.
 * K-016: one solved task is not mastery, so no tier says "usta". The title the student sees at the top is
 * "Baros Kaşifi". A mastery title needs the teacher's approval, which the contract does not carry yet.
 */
const LEVELS = [
  { min: 70, level: 3, title: "Baros Kaşifi" },
  { min: 30, level: 2, title: "Derin Deniz Kaşifi" },
  { min: 0, level: 1, title: "Yeni Kaşif" },
] as const;

export function explorerLevel(twin: StudentTwin): ExplorerLevel {
  const progress = masteryOf(twin).independent_score;
  const current = LEVELS.find((l) => progress >= l.min) ?? LEVELS[LEVELS.length - 1];
  return { title: current.title, level: current.level, progress };
}

export interface NextLevel {
  title: string;
  /** Independent points still missing. */
  pointsLeft: number;
}

/** The next title and how many independent points are missing; null at the top level. */
export function nextLevel(twin: StudentTwin): NextLevel | null {
  const progress = masteryOf(twin).independent_score;
  const next = [...LEVELS].reverse().find((l) => l.min > progress);
  return next ? { title: next.title, pointsLeft: next.min - progress } : null;
}

export function initialsOf(name: string): string {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toLocaleUpperCase("tr-TR") ?? "")
    .join("");
}
