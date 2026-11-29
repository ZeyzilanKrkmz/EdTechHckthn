import "./Doodle.css";

export type DoodleName = "arrow" | "star" | "loop";

const PATHS: Record<DoodleName, string> = {
  // curved arrow pointing right-down
  arrow: "M4 6c14-6 30-4 38 8 3 5 2 10 0 14M42 28l-8-3m8 3 3-8",
  star: "m20 4 4.5 10 10.5.8-8 7 2.6 10.4L20 26.4 10.4 32.2 13 21.8 5 14.8 15.5 14 20 4Z",
  loop: "M4 28c8-18 22-22 28-12 5 9-8 14-12 6-4-8 8-20 24-18",
};

/** Hand-drawn decoration. Hidden in the teacher theme; always aria-hidden. */
export function Doodle({ name, size = 48 }: { name: DoodleName; size?: number }) {
  return (
    <svg
      className="ui-doodle"
      width={size}
      height={size}
      viewBox="0 0 48 40"
      aria-hidden="true"
      focusable="false"
    >
      <path
        d={PATHS[name]}
        fill="none"
        stroke="currentColor"
        strokeWidth="2.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
