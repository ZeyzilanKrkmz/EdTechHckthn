import type { ReactNode } from "react";
import { Icon, type IconName } from "./Icon";
import "./EmptyState.css";

/** Explains why data is absent and what the user can do next. */
export function EmptyState({
  icon = "info",
  title,
  description,
  action,
  testId,
}: {
  icon?: IconName;
  title: string;
  description: string;
  action?: ReactNode;
  testId?: string;
}) {
  return (
    <div className="empty-state" data-testid={testId}>
      <span className="empty-state__icon" aria-hidden="true">
        <Icon name={icon} />
      </span>
      <div>
        <h3>{title}</h3>
        <p>{description}</p>
        {action && <div className="empty-state__action">{action}</div>}
      </div>
    </div>
  );
}
