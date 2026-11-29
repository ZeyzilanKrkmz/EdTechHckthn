import { useId, type CSSProperties } from "react";
import { catalogPlanet } from "./planetCatalog";
import "./PlanetArtwork.css";

/** Teeth of a gear as one path: Mekano's signature. */
function gearPath(cx: number, cy: number, outer: number, inner: number, teeth: number): string {
  const pts: string[] = [];
  const step = (Math.PI * 2) / (teeth * 2);
  for (let i = 0; i < teeth * 2; i++) {
    const r = i % 2 === 0 ? outer : inner;
    const a = i * step;
    pts.push(`${(cx + Math.cos(a) * r).toFixed(1)} ${(cy + Math.sin(a) * r).toFixed(1)}`);
  }
  return `M${pts.join("L")}Z`;
}

function Motif({ id, clip }: { id: string; clip: string }) {
  switch (id) {
    case "baros":
      return (
        <>
          <g className="pa-stroke pa-light" fill="none" strokeWidth="3">
            <circle cx="60" cy="60" r="28" />
            <circle cx="60" cy="60" r="18" />
          </g>
          <circle className="pa-fill-dark" cx="60" cy="60" r="8" />
          <g className="pa-stroke pa-glow pa-orbit" fill="none" strokeWidth="2" strokeDasharray="3 5">
            <circle cx="60" cy="60" r="46" />
            <circle cx="60" cy="60" r="53" />
          </g>
        </>
      );
    case "kimara":
      return (
        <g className="pa-spin">
          {[0, 60, 120, 180, 240, 300].map((deg, i) => (
            <polygon
              key={deg}
              points="60,60 53,28 60,12 67,28"
              className={i % 2 === 0 ? "pa-fill-light" : "pa-fill-dark"}
              stroke="var(--color-text)"
              strokeWidth="1.5"
              transform={`rotate(${deg} 60 60)`}
            />
          ))}
        </g>
      );
    case "mekano":
      return (
        <>
          <ellipse className="pa-stroke pa-glow" cx="60" cy="60" rx="54" ry="22" fill="none" strokeWidth="2" strokeDasharray="4 5" transform="rotate(-20 60 60)" />
          <path className="pa-fill-light pa-spin" d={gearPath(60, 60, 24, 18, 10)} stroke="var(--color-text)" strokeWidth="2" />
          <circle className="pa-fill-dark" cx="60" cy="60" r="7" />
          <path className="pa-fill-glow" d={gearPath(98, 34, 11, 8, 8)} stroke="var(--color-text)" strokeWidth="2" />
        </>
      );
    case "enerya":
      return (
        <g clipPath={`url(#${clip})`} fill="none" strokeLinecap="round" strokeWidth="6">
          <path className="pa-stroke pa-light" d="M16 52c18-14 30 14 46 0s28-12 44 4" />
          <path className="pa-stroke pa-glow pa-drift" d="M16 66c18-14 30 14 46 0s28-12 44 4" opacity="0.9" />
          <path className="pa-stroke pa-light" d="M16 80c18-14 30 14 46 0s28-12 44 4" opacity="0.7" />
        </g>
      );
    case "voltara":
      return (
        <>
          <g className="pa-stroke pa-glow pa-flicker" fill="none" strokeWidth="2.5" strokeDasharray="4 4">
            <path d="M60 14C14 34 14 86 60 106" />
            <path d="M60 14C106 34 106 86 60 106" />
          </g>
          <polygon className="pa-fill-light" points="66,34 46,64 59,64 52,88 76,54 62,54" stroke="var(--color-text)" strokeWidth="2" strokeLinejoin="round" />
        </>
      );
    case "klimya":
      return (
        <g clipPath={`url(#${clip})`}>
          <rect className="pa-fill-light" x="20" y="30" width="80" height="14" />
          <rect className="pa-fill-dark" x="20" y="44" width="80" height="14" />
          <rect className="pa-fill-glow" x="20" y="58" width="80" height="14" />
          <rect className="pa-fill-dark" x="20" y="72" width="80" height="14" />
          <path className="pa-stroke pa-light" d="M30 52c10-10 20 8 32 0s20-8 28 2" fill="none" strokeWidth="3" strokeLinecap="round" />
        </g>
      );
    default:
      return (
        <>
          <g fill="none" strokeWidth="3" strokeLinecap="round">
            <path className="pa-stroke pa-light" d="M44 24c26 14 26 28 0 40s-26 26 0 40" />
            <path className="pa-stroke pa-glow" d="M76 24c-26 14-26 28 0 40s26 26 0 40" />
          </g>
          <g className="pa-stroke" stroke="var(--color-text)" strokeWidth="1.8">
            <line x1="48" y1="34" x2="72" y2="34" />
            <line x1="46" y1="48" x2="74" y2="48" />
            <line x1="52" y1="62" x2="68" y2="62" />
            <line x1="46" y1="76" x2="74" y2="76" />
            <line x1="48" y1="90" x2="72" y2="90" />
          </g>
          <circle className="pa-fill-glow pa-twinkle" cx="98" cy="30" r="7" stroke="var(--color-text)" strokeWidth="1.5" />
          <circle className="pa-fill-light pa-twinkle pa-twinkle--late" cx="22" cy="92" r="5" stroke="var(--color-text)" strokeWidth="1.5" />
        </>
      );
  }
}

/**
 * Drawing of one planet as plain SVG shapes (no external image).
 * Used inside the galaxy map (scaled) and inside PlanetArtwork (full size).
 */
export type PlanetBadge = "lock" | "check" | "none";

const RINGED = new Set(["mekano", "enerya", "genya"]);
const CLOUDY = new Set(["baros", "klimya", "enerya"]);

export function PlanetShapes({
  id,
  locked,
  badge = locked ? "lock" : "none",
  active = false,
}: {
  id: string;
  locked: boolean;
  /** A lock or check glyph on the planet: state is never carried by color alone. */
  badge?: PlanetBadge;
  /** The active planet breathes with a soft atmosphere glow. */
  active?: boolean;
}) {
  const clip = useId();
  const grad = useId();
  const classes = ["pa", locked ? "pa--locked" : "", active ? "pa--active" : ""].filter(Boolean).join(" ");
  return (
    <g className={classes}>
      <defs>
        <clipPath id={clip}>
          <circle cx="60" cy="60" r="38" />
        </clipPath>
        {/* surface depth: lit from the upper left, shaded to the lower right (colors come from --p-* tokens) */}
        <radialGradient id={grad} cx="36%" cy="30%" r="80%">
          <stop offset="0%" className="pa-stop-light" />
          <stop offset="45%" className="pa-stop-base" />
          <stop offset="100%" className="pa-stop-dark" />
        </radialGradient>
      </defs>
      <circle className="pa-atmosphere" cx="60" cy="60" r="46" />
      {RINGED.has(id) && (
        <ellipse className="pa-ring pa-ring--back" cx="60" cy="60" rx="56" ry="14" transform="rotate(-18 60 60)" />
      )}
      <circle cx="60" cy="60" r="38" fill={`url(#${grad})`} stroke="var(--color-text)" strokeWidth="2" />
      <Motif id={id} clip={clip} />
      {CLOUDY.has(id) && (
        <g className="pa-clouds" clipPath={`url(#${clip})`}>
          <ellipse cx="44" cy="46" rx="16" ry="4" />
          <ellipse cx="78" cy="74" rx="18" ry="4" />
        </g>
      )}
      <ellipse className="pa-shine" cx="46" cy="42" rx="10" ry="6" transform="rotate(-30 46 42)" />
      {RINGED.has(id) && (
        <path className="pa-ring pa-ring--front" d="M4 60A56 14 0 0 0 116 60" transform="rotate(-18 60 60)" fill="none" />
      )}
      {locked && (
        <g className="pa-fog" opacity="0.88">
          <ellipse cx="40" cy="58" rx="28" ry="10" />
          <ellipse cx="82" cy="72" rx="28" ry="10" />
          <ellipse cx="60" cy="44" rx="22" ry="8" />
        </g>
      )}
      {badge !== "none" && (
        <g className={`pa-badge pa-badge--${badge}`}>
          <circle cx="94" cy="94" r="14" />
          {badge === "lock" ? (
            <path d="M88 95v-5a6 6 0 0 1 12 0v5m-14 0h16v10H86V95Z" fill="none" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
          ) : (
            <path d="m87 94 5 5 9-10" fill="none" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
          )}
        </g>
      )}
    </g>
  );
}

export function PlanetArtwork({
  id,
  locked = false,
  size = 120,
  badge,
  active = false,
}: {
  id: string;
  locked?: boolean;
  size?: number;
  badge?: PlanetBadge;
  active?: boolean;
}) {
  const style = catalogPlanet(id)?.style;
  if (!style) return null;
  const vars = {
    "--p-base": style.base,
    "--p-light": style.light,
    "--p-dark": style.dark,
    "--p-glow": style.glow,
  } as CSSProperties;
  return (
    <svg
      className="planet-art"
      style={vars}
      width={size}
      height={size}
      viewBox="0 0 120 120"
      aria-hidden="true"
      focusable="false"
    >
      <PlanetShapes id={id} locked={locked} badge={badge} active={active} />
    </svg>
  );
}
