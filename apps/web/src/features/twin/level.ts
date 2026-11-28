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

/** Derived from the independent score only, so guidance never inflates the title. */
export function explorerLevel(twin: StudentTwin): ExplorerLevel {
  const progress = masteryOf(twin).independent_score;
  if (progress >= 70) return { title: "Baros Ustası", level: 3, progress };
  if (progress >= 30) return { title: "Derin Deniz Kaşifi", level: 2, progress };
  return { title: "Yeni Kaşif", level: 1, progress };
}

export function initialsOf(name: string): string {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toLocaleUpperCase("tr-TR") ?? "")
    .join("");
}
