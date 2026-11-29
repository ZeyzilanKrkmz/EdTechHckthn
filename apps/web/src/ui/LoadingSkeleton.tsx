import "./LoadingSkeleton.css";

/** Stable-height loading feedback. Decorative bars are hidden from assistive technology. */
export function LoadingSkeleton({ label = "İçerik yükleniyor" }: { label?: string }) {
  return (
    <div className="skeleton" role="status" aria-label={label}>
      <span className="sr-only">{label}</span>
      <span className="skeleton__line skeleton__line--short" aria-hidden="true" />
      <span className="skeleton__line" aria-hidden="true" />
      <span className="skeleton__line skeleton__line--medium" aria-hidden="true" />
    </div>
  );
}
