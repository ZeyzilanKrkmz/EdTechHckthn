import "./Stat.css";

export function Stat({
  label,
  value,
  note,
  testId,
}: {
  label: string;
  value: string | number;
  note?: string;
  testId?: string;
}) {
  return (
    <div className="ui-stat" data-testid={testId}>
      <span className="ui-stat__label">{label}</span>
      <strong className="ui-stat__value">{value}</strong>
      {note && <span className="ui-stat__note">{note}</span>}
    </div>
  );
}
