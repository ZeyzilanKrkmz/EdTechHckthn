import type { ReactNode } from "react";
import "./stage.css";

/** A thin technical frame around the one learning object of the page. No shadow, small radius. */
export function EditorialFrame({
  label,
  labelledBy,
  testId,
  glow = false,
  children,
}: {
  label?: string;
  labelledBy?: string;
  testId?: string;
  /** The page's one important card: a single light sweep along the border on hover. */
  glow?: boolean;
  children: ReactNode;
}) {
  return (
    <section className={glow ? "ef fx-soft fx-border" : "ef"} aria-labelledby={labelledBy} data-testid={testId}>
      {label && <span className="ef__label">{label}</span>}
      {children}
    </section>
  );
}
