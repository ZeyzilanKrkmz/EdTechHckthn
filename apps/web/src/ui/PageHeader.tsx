import type { ReactNode } from "react";
import "./PageHeader.css";

/** Every page starts with exactly one of these: it owns the page's only h1. */
export function PageHeader({
  id,
  eyebrow,
  title,
  subtitle,
  actions,
}: {
  id: string;
  eyebrow?: string;
  title: string;
  subtitle?: string;
  actions?: ReactNode;
}) {
  return (
    <header className="ui-page-header">
      <div>
        {eyebrow && <p className="ui-page-header__eyebrow">{eyebrow}</p>}
        <h1 id={id} className="ui-page-header__title">
          <span className="ui-page-header__mark">{title}</span>
        </h1>
        {subtitle && <p className="ui-page-header__subtitle">{subtitle}</p>}
      </div>
      {actions && <div className="ui-page-header__actions">{actions}</div>}
    </header>
  );
}
