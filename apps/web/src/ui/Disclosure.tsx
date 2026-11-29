import type { ReactNode } from "react";
import "./Disclosure.css";

/**
 * Shows a short summary and keeps the long text one click away. The text stays in the page
 * (collapsed), so search, screen readers and print still reach it.
 */
export function Disclosure({ summary, children }: { summary: ReactNode; children: ReactNode }) {
  return (
    <details className="ui-disclosure">
      <summary className="ui-disclosure__summary">{summary}</summary>
      <div className="ui-disclosure__body">{children}</div>
    </details>
  );
}
