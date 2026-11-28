import type { ReactNode } from "react";
import { Icon, type IconName } from "./Icon";
import "./Tag.css";

export type TagTone = "neutral" | "brand" | "success" | "warning" | "info" | "danger";

/** Small status label. Meaning is always in the text; the icon is only a hint. */
export function Tag({
  tone = "neutral",
  icon,
  testId,
  children,
}: {
  tone?: TagTone;
  icon?: IconName;
  testId?: string;
  children: ReactNode;
}) {
  return (
    <span className={`ui-tag ui-tag--${tone}`} data-testid={testId}>
      {icon && <Icon name={icon} />}
      {children}
    </span>
  );
}
