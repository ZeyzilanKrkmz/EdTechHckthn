import type { ReactNode } from "react";
import "./SectionCard.css";

export type SectionTone = "plain" | "teal" | "accent" | "info" | "success";

/**
 * The one card anatomy of the dashboards: icon + title, optional short description,
 * content, and one related action. Tones only tint the surface; the anatomy never changes.
 */
export function SectionCard({
  id,
  title,
  description,
  action,
  tone = "plain",
  testId,
  className = "",
  children,
}: {
  id: string;
  title: string;
  description?: string;
  /** The related action (a link or a button), shown in the footer. */
  action?: ReactNode;
  tone?: SectionTone;
  testId?: string;
  className?: string;
  children: ReactNode;
}) {
  return (
    <section
      className={`sc sc--${tone} ${action ? "fx-card" : "fx-soft"} ${className}`.trim()} aria-labelledby={id} data-testid={testId}>
      <header className="sc__head">
        <h2 id={id} className="sc__title">
          {title}
        </h2>
        {description && <p className="sc__desc">{description}</p>}
      </header>
      <div className="sc__body">{children}</div>
      {action && <footer className="sc__action">{action}</footer>}
    </section>
  );
}
