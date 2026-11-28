export type IconName = "check" | "warning" | "lock" | "arrow";

const PATHS: Record<IconName, string> = {
  check: "m3 8.5 3.2 3L13 4.5",
  warning: "M8 2 15 14H1L8 2Zm0 4v4m0 2v.5",
  lock: "M4 7V5a4 4 0 0 1 8 0v2M3 7h10v7H3V7Z",
  arrow: "M3 8h10m-4-4 4 4-4 4",
};

/** Decorative icon: meaning is always carried by adjacent text. */
export function Icon({ name }: { name: IconName }) {
  return (
    <svg
      className="icon"
      width="14"
      height="14"
      viewBox="0 0 16 16"
      aria-hidden="true"
      focusable="false"
    >
      <path
        d={PATHS[name]}
        fill="none"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
