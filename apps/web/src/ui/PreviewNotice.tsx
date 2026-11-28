import type { ReactNode } from "react";
import { Card } from "./Card";
import { Tag } from "./Tag";
import "./PreviewNotice.css";

/**
 * Marks vision features that are designed but not wired to data yet.
 * It always says so in text, so nobody mistakes a preview for a working feature.
 */
export function PreviewCard({
  title,
  headingId,
  children,
}: {
  title: string;
  headingId: string;
  children: ReactNode;
}) {
  return (
    <Card tone="sunk" labelledBy={headingId} className="ui-preview" testId={`preview-${headingId}`}>
      <div className="ui-preview__head">
        <h3 id={headingId}>{title}</h3>
        <Tag tone="warning" icon="clock">
          Önizleme · yakında
        </Tag>
      </div>
      {children}
    </Card>
  );
}
