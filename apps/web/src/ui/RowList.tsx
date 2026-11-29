import type { ReactNode } from "react";
import "./RowList.css";

/**
 * The one list anatomy of the dashboards: a list of bordered rows. Every row has a head
 * (title, optional tag, optional meta on the right) and an optional body line.
 * Pages never style their own `ul/li` rows; they use this pair.
 */
export function RowList({
  ordered = false,
  columns = 1,
  label,
  testId,
  children,
}: {
  /** Numbered rows (`ol`), for steps that have an order. */
  ordered?: boolean;
  /** 2 puts rows side by side on wide screens; they stack on narrow ones. */
  columns?: 1 | 2;
  label?: string;
  testId?: string;
  children: ReactNode;
}) {
  const Tagname = ordered ? "ol" : "ul";
  return (
    <Tagname className={`ui-rows ui-rows--${columns}${ordered ? " ui-rows--ordered" : ""}`} aria-label={label} data-testid={testId}>
      {children}
    </Tagname>
  );
}

export function RowItem({
  title,
  tag,
  meta,
  mutedBody = false,
  testId,
  data,
  children,
}: {
  title?: ReactNode;
  /** A `Tag` (status, group). */
  tag?: ReactNode;
  /** Short value on the right of the head: a count, a score, citations. */
  meta?: ReactNode;
  /** Quieter, smaller body (secondary text such as a list of names). */
  mutedBody?: boolean;
  testId?: string;
  /** Extra `data-*` attributes (for example a count a test reads). */
  data?: Record<`data-${string}`, string | number>;
  /** Optional body under the head: text, tags, a button. */
  children?: ReactNode;
}) {
  return (
    <li className="ui-row" data-testid={testId} {...data}>
      <div className="ui-row__head">
        {title && <strong className="ui-row__title">{title}</strong>}
        {tag}
        {meta && <span className="ui-row__meta">{meta}</span>}
      </div>
      {children && <div className={`ui-row__body${mutedBody ? " ui-row__body--muted" : ""}`}>{children}</div>}
    </li>
  );
}
