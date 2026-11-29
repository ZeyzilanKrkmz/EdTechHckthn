import type { ReactNode } from "react";
import { Icon, type IconName } from "../Icon";
import "./stage.css";

export type SlotState = "earned" | "active" | "locked";

/** A shelf of specimens: they stand on a board, like a museum case, not in a grid of cards. */
export function CollectionShelf({
  id,
  title,
  note,
  progress,
  children,
}: {
  id: string;
  title: string;
  note?: string;
  /** 0..1: how much of the track is filled (earned / total). */
  progress?: number;
  children: ReactNode;
}) {
  return (
    <section className="shelf" aria-labelledby={id}>
      <h2 id={id} className="shelf__title">
        {title}
      </h2>
      {note && <p className="shelf__note">{note}</p>}
      <ul className="shelf__row">{children}</ul>
      <div className="shelf__board" aria-hidden="true">
        {progress !== undefined && (
          <span className="shelf__fill" style={{ width: `${Math.round(Math.min(Math.max(progress, 0), 1) * 100)}%` }} />
        )}
      </div>
    </section>
  );
}

/**
 * One numbered place in the collection.
 * earned = the object on a plinth with a small seal, active = an open slot on the route,
 * locked = a quiet silhouette plus the written rule that opens it.
 */
export function SpecimenSlot({
  number,
  name,
  state,
  icon,
  condition,
  testId,
  children,
}: {
  number: number;
  name: string;
  state: SlotState;
  icon: IconName;
  /** Earned: what it proves. Active/locked: what opens it. */
  condition: string;
  testId?: string;
  children?: ReactNode;
}) {
  return (
    <li
      className={`slot slot--${state} ${
        state === "active" ? "fx-card fx-border fx-selected" : state === "earned" ? "fx-soft fx-tone-success" : "fx-soft fx-tone-locked"
      }`}
      data-testid={testId}
      data-state={state}
    >
      <span className="slot__no">{String(number).padStart(2, "0")}</span>
      <span className="slot__well fx-icon" aria-hidden="true">
        <Icon name={state === "locked" ? icon : icon} />
        {state === "earned" && (
          <span className="slot__seal">
            <Icon name="check" />
          </span>
        )}
      </span>
      {state === "earned" ? (
        <div className="slot__plinth">
          <h3 className="slot__name">{name}</h3>
          <p className="slot__text">{condition}</p>
        </div>
      ) : (
        <>
          <h3 className="slot__name">{name}</h3>
          <p className="slot__lock">
            {state === "locked" && <Icon name="lock" />}
            <span>
              {state === "active" ? "Açık yuva: " : "Kilitli: "}
              {condition}
            </span>
          </p>
        </>
      )}
      <span className="sr-only">
        {state === "earned" ? "Kazanıldı" : state === "active" ? "Aktif yuva" : "Kilitli"}
      </span>
      {children}
    </li>
  );
}

/** Upcoming items as a plain numbered catalog list. */
export function Catalog({
  items,
}: {
  items: readonly { number: number; name: string; rule: string; testId?: string }[];
}) {
  return (
    <ol className="catalog">
      {items.map((i) => (
        <li key={i.number} className="catalog__row" data-testid={i.testId} data-state="preview">
          <span className="catalog__no">{String(i.number).padStart(2, "0")}</span>
          <span>
            <span className="catalog__name">{i.name}</span>
            <span className="catalog__rule">{i.rule}</span>
          </span>
        </li>
      ))}
    </ol>
  );
}

/** An empty atlas page: outlined card silhouettes and one sentence, instead of an alert box. */
export function AtlasEmpty({ children }: { children: ReactNode }) {
  return (
    <div className="atlas-empty" data-testid="no-cards">
      <div className="atlas-empty__page" aria-hidden="true">
        <Icon name="star" />
      </div>
      <div className="atlas-empty__content">{children}</div>
    </div>
  );
}
