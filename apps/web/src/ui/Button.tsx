import type { ButtonHTMLAttributes, ReactNode, Ref } from "react";
import { Icon, type IconName } from "./Icon";
import "./Button.css";

type Variant = "primary" | "secondary" | "ghost" | "destructive";

interface CommonProps {
  variant?: Variant;
  icon?: IconName;
  /** Shows a spinner and blocks repeat clicks while keeping the label (no layout shift). */
  loading?: boolean;
  children: ReactNode;
  ref?: Ref<HTMLButtonElement>;
}

type LinkProps = CommonProps & { href: string; onClick?: never };
type ActionProps = CommonProps &
  Omit<ButtonHTMLAttributes<HTMLButtonElement>, "children"> & { href?: undefined };

/** One button for the whole app: renders <a> when it navigates, <button> when it acts. */
export function Button(props: LinkProps | ActionProps) {
  const { variant = "primary", icon, children, loading = false } = props;
  const className = `ui-btn ui-btn--${variant}${variant === "primary" ? " fx-cta" : ""}`;
  const content = (
    <>
      {loading ? <span className="ui-btn__spinner" aria-hidden="true" /> : icon && <Icon name={icon} />}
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

  const { variant: _v, icon: _i, children: _c, loading: _l, ref, type = "button", disabled, ...rest } = props;
  return (
    <button
      ref={ref}
      className={className}
      type={type}
      disabled={disabled}
      aria-busy={loading || undefined}
      aria-disabled={loading || undefined}
      {...rest}
      onClick={loading ? undefined : rest.onClick}
    >
      {content}
    </button>
  );
}
