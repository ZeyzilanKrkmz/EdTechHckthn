import type { ButtonHTMLAttributes, ReactNode } from "react";
import { Icon, type IconName } from "./Icon";
import "./Button.css";

type Variant = "primary" | "secondary" | "ghost";

interface CommonProps {
  variant?: Variant;
  icon?: IconName;
  children: ReactNode;
}

type LinkProps = CommonProps & { href: string; onClick?: never };
type ActionProps = CommonProps &
  Omit<ButtonHTMLAttributes<HTMLButtonElement>, "children"> & { href?: undefined };

/** One button for the whole app: renders <a> when it navigates, <button> when it acts. */
export function Button(props: LinkProps | ActionProps) {
  const { variant = "primary", icon, children } = props;
  const className = `ui-btn ui-btn--${variant}`;
  const content = (
    <>
      {icon && <Icon name={icon} />}
      <span>{children}</span>
    </>
  );

  if (props.href !== undefined) {
    const external = /^https?:/.test(props.href);
    return (
      <a
        className={className}
        href={props.href}
        {...(external ? { target: "_blank", rel: "noopener noreferrer" } : {})}
      >
        {content}
        {external && <span className="sr-only"> (yeni sekmede açılır)</span>}
      </a>
    );
  }

  const { variant: _v, icon: _i, children: _c, type = "button", ...rest } = props;
  return (
    <button className={className} type={type} {...rest}>
      {content}
    </button>
  );
}
