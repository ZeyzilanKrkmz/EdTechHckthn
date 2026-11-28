import type { ReactNode } from "react";
import { Doodle, type DoodleName } from "./Doodle";
import "./MarginNote.css";

/**
 * A handwritten note in the margin of the notebook page.
 * Extra reading help, never the only place where important information lives.
 */
export function MarginNote({
  children,
  doodle,
}: {
  children: ReactNode;
  doodle?: DoodleName;
}) {
  return (
    <p className="ui-margin-note">
      {doodle && <Doodle name={doodle} size={40} />}
      <span>{children}</span>
    </p>
  );
}
