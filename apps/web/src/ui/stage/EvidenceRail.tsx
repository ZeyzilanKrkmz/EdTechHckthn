import "./stage.css";

export type EvidenceKind = "independent" | "assisted" | "energy";

export interface EvidenceValue {
  kind: EvidenceKind;
  label: string;
  value: number;
  testId?: string;
}

const TICKS = [0, 25, 50, 75, 100];
/** Labels sit above or below the line so close values (62 and 70) never collide. */
const ABOVE: Record<EvidenceKind, boolean> = { independent: false, assisted: true, energy: false };

/**
 * Several measurements on ONE 0..100 line, so they can be compared at a glance.
 * Each marker has its own shape and a written value: color is never the only signal.
 */
export function EvidenceRail({ title, values }: { title: string; values: readonly EvidenceValue[] }) {
  return (
    <div className="er">
      <p className="er__head">{title}</p>
      <div className="er__axis" aria-hidden="true">
        <div className="er__line" />
        {TICKS.map((t) => (
          <span key={t} className="er__tick" style={{ left: `${t}%` }}>
            <span>{t}</span>
          </span>
        ))}
        {values.map((v) => {
          const pct = Math.min(Math.max(v.value, 0), 100);
          return (
            <span key={v.kind}>
              <span className={`er__marker er__marker--${v.kind}`} style={{ left: `${pct}%` }} />
              <span className="er__value" style={{ left: `${pct}%`, top: ABOVE[v.kind] ? 0 : 42 }}>
                {v.value}
              </span>
            </span>
          );
        })}
      </div>
      <ul className="er__legend">
        {values.map((v) => (
          <li key={v.kind} data-testid={v.testId}>
            <span className={`er__swatch er__swatch--${v.kind}`} aria-hidden="true" />
            <span>{v.label}</span>
            <strong>{v.value}/100</strong>
          </li>
        ))}
      </ul>
    </div>
  );
}
