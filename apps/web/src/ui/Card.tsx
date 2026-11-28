import type { ReactNode } from "react";
import "./Card.css";

export type CardTone = "plain" | "brand" | "sunk" | "success" | "warning" | "note";

interface Props {
  tone?: CardTone;
  /** id of the heading that names this card (keeps regions accessible). */
  labelledBy?: string;
  className?: string;
  testId?: string;
  children: ReactNode;
}

export function Card({ tone = "plain", labelledBy, className = "", testId, children }: Props) {
  return (
    <section
      className={`ui-card ui-card--${tone} fx-soft ${className}`.trim()}
      aria-labelledby={labelledBy}
      data-testid={testId}
    >
      {children}
    </section>
  );
}
