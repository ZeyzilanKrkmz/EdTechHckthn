import { motion, useReducedMotion } from "motion/react";
import type { ButtonHTMLAttributes, ReactNode } from "react";
import { Icon, type IconName } from "../../ui";
import "./TactileButton.css";

export type TactileVariant = "primary" | "secondary" | "success";

interface CommonProps {
  variant?: TactileVariant;
  icon?: IconName;
  /** Spinner + disabled + aria-busy while an action runs; the label stays (no layout shift). */
  loading?: boolean;
  testId?: string;
  children: ReactNode;
}

type LinkProps = CommonProps & { href: string; onClick?: never; disabled?: never };
type ActionProps = CommonProps &
  Omit<ButtonHTMLAttributes<HTMLButtonElement>, "children" | "onDrag" | "onDragStart" | "onDragEnd" | "onAnimationStart"> & {
    href?: undefined;
  };

/** Compact spring: clear press feedback without the old offset-shadow key effect. */
const SPRING = { type: "spring", stiffness: 500, damping: 28, mass: 0.55 } as const;

/**
 * The main action button of the student screens: it lifts slightly on hover and compresses on tap.
 * Disabled buttons and reduced-motion users get no movement. Always at least 44px tall.
 */
export function TactileButton(props: LinkProps | ActionProps) {
  const { variant = "primary", icon, children, testId, loading = false } = props;
  const reduced = useReducedMotion();
  const disabled = props.href === undefined && (Boolean(props.disabled) || loading);
  const still = reduced || disabled;
  const motionProps = still
    ? {}
    : { whileHover: { y: -1, scale: 1.01 }, whileTap: { y: 0, scale: 0.98 }, transition: SPRING };
  const className = `tactile tactile--${variant}${variant === "primary" ? " fx-cta" : ""}`;
  const content = (
    <>
      {loading ? <span className="tactile__spinner" aria-hidden="true" /> : icon && <Icon name={icon} />}
      <span>{children}</span>
    </>
  );

  if (props.href !== undefined) {
    const external = /^https?:/.test(props.href);
    return (
      <motion.a
        className={className}
        href={props.href}
        data-testid={testId}
        {...(external ? { target: "_blank", rel: "noopener noreferrer" } : {})}
        {...motionProps}
      >
        {content}
        {external && <span className="sr-only"> (yeni sekmede açılır)</span>}
      </motion.a>
    );
  }

  const { variant: _v, icon: _i, children: _c, testId: _t, loading: _l, type = "button", disabled: _d, ...rest } = props;
  return (
    <motion.button
      className={className}
      type={type}
      data-testid={testId}
      disabled={disabled}
      aria-busy={loading || undefined}
      {...rest}
      {...motionProps}
    >
      {content}
    </motion.button>
  );
}
