import type { ReactNode } from "react";
import "./ProfileSummary.css";

/** Round initials badge with a name line and an optional tag: who this page is about. */
export function ProfileSummary({
  initials,
  name,
  detail,
  tag,
}: {
  initials: string;
  name: string;
  detail?: string;
  tag?: ReactNode;
}) {
  return (
    <div className="ui-profile">
      <span className="ui-profile__avatar" aria-hidden="true">
        {initials}
      </span>
      <div className="ui-profile__who">
        <strong>{name}</strong>
        {detail && <span className="ui-profile__detail">{detail}</span>}
      </div>
      {tag}
    </div>
  );
}
