import type { ReactNode } from "react";
import "./MetricStrip.css";

export interface MetricItem {
  label: string;
  value: ReactNode;
  note?: string;
  testId?: string;
}

/** Compact, comparable values for analytical teacher pages. */
export function MetricStrip({ label, items }: { label: string; items: readonly MetricItem[] }) {
  return (
    <dl className="metric-strip" aria-label={label}>
      {items.map((item) => (
        <div className="metric-strip__item fx-soft" key={item.label} data-testid={item.testId}>
          <dt>{item.label}</dt>
          <dd>{item.value}</dd>
          {item.note && <span>{item.note}</span>}
        </div>
      ))}
    </dl>
  );
}
