import type { ReactNode } from "react";
import "./SectionCard.css";

export type SectionTone = "plain" | "teal" | "accent" | "info" | "success" | "danger";

/**
 * The one card anatomy of the dashboards: icon + title, optional short description,
 * content, and one related action. Tones only tint the surface; the anatomy never changes.
 */
export function SectionCard({
  id,
  eyebrow,
  title,
  description,
  action,
  tone = "plain",
  testId,
  className = "",
  children,
}: {
  id: string;
  /** Small line above the title ("Öncelikli içgörü", "Tehlikeli işlem"). */
  eyebrow?: string;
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
      className={`sc sc--${tone} ${action ? "fx-card" : "fx-soft"}${tone === "danger" ? " fx-tone-danger" : ""} ${className}`.trim()} aria-labelledby={id} data-testid={testId}>
      <header className="sc__head">
        {eyebrow && <p className="sc__eyebrow">{eyebrow}</p>}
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
