import type { ReactNode } from "react";
import { Icon, type IconName } from "./Icon";
import "./EmptyState.css";

/** Explains why data is absent and what the user can do next. */
export function EmptyState({
  icon = "info",
  title,
  description,
  action,
  headingLevel = 3,
  testId,
}: {
  icon?: IconName;
  title: string;
  description: string;
  action?: ReactNode;
  /** Pick the level that follows the page heading above it (h2 right under the page h1). */
  headingLevel?: 2 | 3;
  testId?: string;
}) {
  const Heading = `h${headingLevel}` as const;
  return (
    <div className="empty-state" data-testid={testId}>
      <span className="empty-state__icon" aria-hidden="true">
        <Icon name={icon} />
      </span>
      <div>
        <Heading>{title}</Heading>
        <p>{description}</p>
        {action && <div className="empty-state__action">{action}</div>}
      </div>
    </div>
  );
}
