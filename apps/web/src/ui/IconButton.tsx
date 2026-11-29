import type { ButtonHTMLAttributes } from "react";
import { Icon, type IconName } from "./Icon";
import "./IconButton.css";

/** Square icon-only button, always 44px. The accessible name is required because there is no text. */
export function IconButton({
  icon,
  label,
  pressed,
  expanded,
  className = "",
  type = "button",
  ...rest
}: {
  icon: IconName;
  label: string;
  pressed?: boolean;
  expanded?: boolean;
} & Omit<ButtonHTMLAttributes<HTMLButtonElement>, "children" | "aria-label">) {
  return (
    <button
      type={type}
      className={`icon-btn ${className}`.trim()}
      aria-label={label}
      aria-pressed={pressed}
      aria-expanded={expanded}
      {...rest}
    >
      <Icon name={icon} />
    </button>
  );
}
