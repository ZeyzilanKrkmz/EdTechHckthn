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
  | "swap"
  | "trophy"
  | "flame"
  | "clock"
  | "play"
  | "flask"
  | "user"
  | "plus"
  | "shield"
  | "book"
  | "bolt"
  | "info"
  | "menu"
  | "close"
  | "chevron"
  | "settings"
  | "help"
  | "logout"
  | "bell"
  | "search"
  | "send"
  | "image"
  | "mic"
  | "volume"
  | "stop";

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
  trophy: "M5 2h6v4a3 3 0 0 1-6 0V2ZM2 3h3m6 0h3M8 9v3m-3 2h6",
  flame: "M8 14c3 0 4-2 4-4 0-3-3-4-3-8-3 2-5 4-5 7 0 3 2 5 4 5Z",
  clock: "M8 3a5 5 0 1 0 0 10A5 5 0 0 0 8 3Zm0 2.5V8l2 1.5",
  play: "M5 3l8 5-8 5V3Z",
  flask: "M6 2h4M7 2v4L3 13h10L9 6V2",
  user: "M8 8a3 3 0 1 0 0-6 3 3 0 0 0 0 6Zm-5 6c0-3 2-4 5-4s5 1 5 4",
  plus: "M8 3v10M3 8h10",
  shield: "M8 2l5 2v4c0 3-2 5-5 6-3-1-5-3-5-6V4l5-2Z",
  book: "M3 3h4a1 1 0 0 1 1 1v9a1 1 0 0 0-1-1H3V3Zm10 0H9a1 1 0 0 0-1 1v9a1 1 0 0 1 1-1h4V3Z",
  bolt: "M9 2 4 9h4l-1 5 5-7H8l1-5Z",
  info: "M8 3a5 5 0 1 0 0 10A5 5 0 0 0 8 3Zm0 4v4m0-6v.5",
  menu: "M2.5 4h11M2.5 8h11M2.5 12h11",
  close: "m3.5 3.5 9 9m0-9-9 9",
  chevron: "m4 6 4 4 4-4",
  settings: "M8 10a2 2 0 1 0 0-4 2 2 0 0 0 0 4Zm0-8v1.5m0 9V14m6-6h-1.5m-9 0H2m10.2-4.2-1 1m-6.4 6.4-1 1m8.4 0-1-1M4.8 4.8l-1-1",
  help: "M8 3a5 5 0 1 0 0 10A5 5 0 0 0 8 3ZM6.5 6.5a1.5 1.5 0 1 1 2 1.4c-.4.2-.5.5-.5 1M8 11v.5",
  logout: "M6 2.5H3.5v11H6M10 5l3 3-3 3M13 8H6",
  bell: "M4 11V7a4 4 0 0 1 8 0v4l1 1.5H3L4 11Zm2.5 3h3",
  search: "M7 11.5a4.5 4.5 0 1 0 0-9 4.5 4.5 0 0 0 0 9Zm3.5 0 3 3",
  send: "M14 2 7 9m7-7-4.5 12L7 9 2 6.5 14 2Z",
  mic: "M8 10a2 2 0 0 0 2-2V4a2 2 0 1 0-4 0v4a2 2 0 0 0 2 2Zm-4-2a4 4 0 0 0 8 0M8 12v2",
  volume: "M2.5 6h2.5L8.5 3v10L5 10H2.5V6Zm8.5-.5a3.5 3.5 0 0 1 0 5M12.5 3.5a6.5 6.5 0 0 1 0 9",
  stop: "M4.5 4.5h7v7h-7v-7Z",
  image: "M2.5 3h11v10h-11V3Zm0 8 3.5-3.5 3 3 2-2 2.5 2.5M10.5 6.2h.01",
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
