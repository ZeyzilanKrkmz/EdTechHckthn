import type { ReactNode } from "react";
import { Button } from "./Button";
import { Icon, type IconName } from "./Icon";
import "./StatusMessage.css";

export type StatusKind = "loading" | "error" | "empty" | "info" | "success";

const ICON: Record<StatusKind, IconName> = {
  loading: "clock",
  error: "warning",
  empty: "info",
  info: "info",
  success: "check",
};

/** One place for loading / error / empty / info / success messages. */
export function StatusMessage({
  kind,
  children,
  onRetry,
  retryDisabled,
  testId,
}: {
  kind: StatusKind;
  children: ReactNode;
  onRetry?: () => void;
  retryDisabled?: boolean;
  testId?: string;
}) {
  return (
    <div
      className={`ui-status ui-status--${kind}`}
      role={kind === "error" ? "alert" : "status"}
      data-testid={testId}
    >
      <Icon name={ICON[kind]} />
      <div className="ui-status__body">
        <div>{children}</div>
        {onRetry && (
          <Button variant="secondary" onClick={onRetry} disabled={retryDisabled}>
            Tekrar dene
          </Button>
        )}
      </div>
    </div>
  );
}
