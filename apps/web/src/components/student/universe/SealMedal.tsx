import { useId } from "react";
import type { Seal } from "../../../features/universe/state";
import "./SealMedal.css";

/**
 * The door seal as a small medal drawing (own SVG, no image):
 *  - none: an empty dashed socket with a lock
 *  - silver: cool metal, a book on the shield (opened WITH guidance)
 *  - gold: warm metal, a star on the shield and a stronger glow (opened ALONE)
 * The shape of the emblem differs per seal, so it never relies on color alone.
 */
export function SealMedal({ seal, size = 64 }: { seal: Seal; size?: number }) {
  const gid = useId();
  const rim = `${gid}-rim`;
  const face = `${gid}-face`;
  return (
    <svg
      className={`seal-medal seal-medal--${seal}`}
      width={size}
      height={size}
      viewBox="0 0 64 64"
      aria-hidden="true"
      focusable="false"
    >
      {seal !== "none" && (
        <defs>
          {/* controlled metallic sweep: light edge, soft body, darker rim */}
          <linearGradient id={rim} x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" className="seal-stop-hi" />
            <stop offset="50%" className="seal-stop-mid" />
            <stop offset="100%" className="seal-stop-lo" />
          </linearGradient>
          <radialGradient id={face} cx="35%" cy="28%" r="85%">
            <stop offset="0%" className="seal-stop-hi" />
            <stop offset="100%" className="seal-stop-mid" />
          </radialGradient>
        </defs>
      )}
      {seal === "none" ? (
        <>
          <circle className="seal-medal__socket" cx="32" cy="32" r="27" />
          <path
            className="seal-medal__lock"
            d="M24 30v-4a8 8 0 0 1 16 0v4m-19 0h22v15H21V30Z"
            fill="none"
          />
        </>
      ) : (
        <>
          <circle className="seal-medal__glow" cx="32" cy="32" r="31" />
          <circle cx="32" cy="32" r="27" fill={`url(#${rim})`} className="seal-medal__rim" />
          <circle cx="32" cy="32" r="21" fill={`url(#${face})`} className="seal-medal__face" />
          <circle className="seal-medal__inner" cx="32" cy="32" r="18.5" fill="none" />
          <path className="seal-medal__shield" d="M32 15 46 20v10c0 8-6 13-14 17-8-4-14-9-14-17V20l14-5Z" />
          {seal === "silver" ? (
            <path
              className="seal-medal__emblem"
              d="M22 24h8a2 2 0 0 1 2 2v14a2 2 0 0 0-2-2h-8V24Zm20 0h-8a2 2 0 0 0-2 2v14a2 2 0 0 1 2-2h8V24Z"
            />
          ) : (
            <path
              className="seal-medal__emblem"
              d="m32 21 3.2 6.6 7.2 1-5.2 5.1 1.3 7.2L32 37.4l-6.5 3.5 1.3-7.2-5.2-5.1 7.2-1L32 21Z"
            />
          )}
        </>
      )}
    </svg>
  );
}
