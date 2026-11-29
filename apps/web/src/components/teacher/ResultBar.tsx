import { level, percent } from "../../features/teacher/resultLevel";
import { Tag } from "../../ui";
import "./StudentAnalysis.css";

export function LevelTag({ ratio, threshold }: { ratio: number; threshold?: number }) {
  const mark = level(ratio, threshold);
  return <Tag tone={mark.tone}>{mark.label}</Tag>;
}

/** A coloured bar for a 0..1 result; `average` draws a marker. The numbers are written next to it. */
export function ResultBar({ ratio, average, threshold }: { ratio: number; average?: number; threshold?: number }) {
  return (
    <div className="student-chart__bar" aria-hidden="true">
      <div
        className={`student-chart__fill student-chart__fill--${level(ratio, threshold).key}`}
        style={{ width: `${percent(ratio)}%` }}
      />
      {average !== undefined && <div className="student-chart__average" style={{ left: `${percent(average)}%` }} />}
    </div>
  );
}
