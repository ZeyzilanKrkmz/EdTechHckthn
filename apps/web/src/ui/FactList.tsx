import type { ReactNode } from "react";
import "./FactList.css";

export interface Fact {
  label: string;
  value: ReactNode;
  testId?: string;
}

/** Label and value pairs (a description list). Pages never lay `dl` out with their own CSS. */
export function FactList({ facts }: { facts: readonly Fact[] }) {
  return (
    <dl className="ui-facts">
      {facts.map((f) => (
        <div key={f.label} className="ui-facts__item">
          <dt>{f.label}</dt>
          <dd data-testid={f.testId}>{f.value}</dd>
        </div>
      ))}
    </dl>
  );
}
