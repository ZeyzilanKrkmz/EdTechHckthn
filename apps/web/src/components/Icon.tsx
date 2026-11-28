export type IconName =
  | "check"
  | "warning"
  | "lock"
  | "arrow"
  | "home"
  | "planet"
  | "tasks"
  | "star"
  | "chart"
  | "doc"
  | "refresh"
  | "swap";

const PATHS: Record<IconName, string> = {
  check: "m3 8.5 3.2 3L13 4.5",
  warning: "M8 2 15 14H1L8 2Zm0 4v4m0 2v.5",
  lock: "M4 7V5a4 4 0 0 1 8 0v2M3 7h10v7H3V7Z",
  arrow: "M3 8h10m-4-4 4 4-4 4",
  home: "M2 8 8 2l6 6M4 7v7h8V7",
  planet: "M8 3a5 5 0 1 0 0 10A5 5 0 0 0 8 3ZM1.5 10.5c0-1.6 3-3 6.5-3s6.5 1.4 6.5 3",
  tasks: "M3 4h10M3 8h10M3 12h6",
  star: "m8 2 1.8 4 4.2.4-3.2 2.8 1 4.1L8 11.2l-3.8 2.1 1-4.1L2 6.4 6.2 6 8 2Z",
  chart: "M3 13V7m5 6V3m5 10V9",
  doc: "M4 2h6l3 3v9H4V2Zm6 0v3h3",
  refresh: "M13 8a5 5 0 1 1-1.5-3.5M13 2v3h-3",
  swap: "M3 6h10l-3-3m3 7H3l3 3",
};

/** Decorative icon: meaning is always carried by adjacent text. */
export function Icon({ name }: { name: IconName }) {
  return (
    <svg
      className="icon"
      width="16"
      height="16"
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
