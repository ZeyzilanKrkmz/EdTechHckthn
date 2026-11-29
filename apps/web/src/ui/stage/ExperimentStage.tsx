import type { ReactNode } from "react";
import "./stage.css";

/** The main visual area of an experiment: framed like a figure in a science book. */
export function ExperimentStage({
  caption,
  testId,
  children,
}: {
  caption?: string;
  testId?: string;
  children: ReactNode;
}) {
  return (
    <figure className="xs" data-testid={testId}>
      <div className="xs__body">{children}</div>
      {caption && <figcaption className="xs__caption">{caption}</figcaption>}
    </figure>
  );
}
