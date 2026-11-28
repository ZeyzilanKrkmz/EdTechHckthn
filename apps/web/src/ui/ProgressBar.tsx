import "./ProgressBar.css";

type Tone = "brand" | "success" | "accent";

/** Value is always shown as text too, so the bar is never the only signal. */
export function ProgressBar({
  value,
  max = 100,
  label,
  tone = "brand",
  testId,
}: {
  value: number;
  max?: number;
  label: string;
  tone?: Tone;
  testId?: string;
}) {
  const clamped = Math.min(Math.max(value, 0), max);
  const pct = max === 0 ? 0 : (clamped / max) * 100;
  return (
    <div className="ui-progress" data-testid={testId}>
      <div className="ui-progress__head">
        <span>{label}</span>
        <strong>
          {clamped}/{max}
        </strong>
      </div>
      <div
        className="ui-progress__track"
        role="progressbar"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={max}
        aria-valuenow={clamped}
      >
        <div className={`ui-progress__fill ui-progress__fill--${tone}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}
