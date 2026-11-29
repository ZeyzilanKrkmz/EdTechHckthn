import { useEffect, useRef } from "react";
import { Button } from "./Button";
import "./ConfirmDialog.css";

/** Focused confirmation for consequential actions. */
export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel,
  busy = false,
  items,
  warning,
  onConfirm,
  onCancel,
}: {
  open: boolean;
  title: string;
  description: string;
  confirmLabel: string;
  busy?: boolean;
  /** What exactly will change: listed so nobody confirms blindly. */
  items?: readonly string[];
  /** Shown prominently, e.g. that the action cannot be undone. */
  warning?: string;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  const cancelRef = useRef<HTMLButtonElement>(null);
  const dialogRef = useRef<HTMLElement>(null);
  const previousFocus = useRef<HTMLElement | null>(null);

  useEffect(() => {
    if (!open) return;
    previousFocus.current = document.activeElement as HTMLElement | null;
    cancelRef.current?.focus();
    return () => previousFocus.current?.focus();
  }, [open]);

  if (!open) return null;
  return (
    <div className="dialog-backdrop">
      <section
        ref={dialogRef}
        className="confirm-dialog"
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="confirm-title"
        aria-describedby="confirm-description"
        aria-busy={busy || undefined}
        onKeyDown={(event) => {
          if (event.key === "Escape" && !busy) onCancel();
          if (event.key === "Tab") {
            const controls = dialogRef.current?.querySelectorAll<HTMLElement>(
              "button:not(:disabled), a[href], input:not(:disabled), select:not(:disabled), textarea:not(:disabled)",
            );
            if (!controls?.length) return;
            const first = controls[0];
            const last = controls[controls.length - 1];
            if (event.shiftKey && document.activeElement === first) {
              event.preventDefault();
              last.focus();
            } else if (!event.shiftKey && document.activeElement === last) {
              event.preventDefault();
              first.focus();
            }
          }
        }}
      >
        <p className="confirm-dialog__eyebrow">Onay gerekli</p>
        <h2 id="confirm-title">{title}</h2>
        <p id="confirm-description">{description}</p>
        {items && items.length > 0 && (
          <ul className="confirm-dialog__items" aria-label="Etkilenecek veriler">
            {items.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        )}
        {warning && (
          <p className="confirm-dialog__warning" role="note">
            {warning}
          </p>
        )}
        <div className="confirm-dialog__actions">
          <Button ref={cancelRef} variant="ghost" onClick={onCancel} disabled={busy}>
            Vazgeç
          </Button>
          <Button variant="destructive" onClick={onConfirm} loading={busy} icon="refresh">
            {busy ? "Sıfırlanıyor..." : confirmLabel}
          </Button>
        </div>
      </section>
    </div>
  );
}
