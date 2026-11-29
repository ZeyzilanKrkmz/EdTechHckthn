import type { ReactNode } from "react";
import "./TagList.css";

/** A wrapping row of `Tag`s. Pages never lay tags out with their own flex rules. */
export function TagList({ label, children }: { label?: string; children: ReactNode }) {
  return (
    <div className="ui-taglist" role={label ? "group" : undefined} aria-label={label}>
      {children}
    </div>
  );
}
