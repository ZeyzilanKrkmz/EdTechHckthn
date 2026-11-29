import type { ReactNode } from "react";
import "./Toolbar.css";

/** A row of filters (search, selects, a reset button) that wraps on narrow screens. */
export function Toolbar({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="ui-toolbar" role="search" aria-label={label}>
      {children}
    </div>
  );
}
