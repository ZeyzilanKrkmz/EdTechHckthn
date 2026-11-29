import type { ReactNode } from "react";
import "./stage.css";

/** The learning area of a page: content flows in one composition, it is not boxed piece by piece. */
export function LearningCanvas({ children, tight = false }: { children: ReactNode; tight?: boolean }) {
  return <div className={tight ? "lc lc--tight" : "lc"}>{children}</div>;
}

/** Main column plus an annotation rail (the rail drops below on narrow screens). */
export function CanvasSplit({ children }: { children: ReactNode }) {
  return <div className="lc-split">{children}</div>;
}
