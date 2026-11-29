import type { ReactNode } from "react";
import "./stage.css";

/** A narrow note beside the main content, separated by a thin vertical rule (Kiko's pedagogical notes). */
export function AnnotationRail({
  title,
  id,
  testId,
  children,
}: {
  title: string;
  id: string;
  testId?: string;
  children: ReactNode;
}) {
  return (
    <aside className="rail" aria-labelledby={id} data-testid={testId}>
      <h2 id={id} className="rail__title">
        {title}
      </h2>
      <div className="rail__body">{children}</div>
    </aside>
  );
}
