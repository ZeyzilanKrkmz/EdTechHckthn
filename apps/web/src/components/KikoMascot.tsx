import type { KikoMood } from "../api/types";
import { MOOD_LABEL } from "../features/kiko/moods";
import kikoImage from "../assets/mascot/kiko.jpeg";
import "./KikoMascot.css";

/**
 * Project-provided mascot (assests/mascot/Kiko.jpeg). The artwork has a single pose,
 * so the mood is expressed by motion plus a small overlay badge and a text label.
 */
function MoodBadge({ mood }: { mood: KikoMood }) {
  switch (mood) {
    case "thinking":
      return (
        <g className="kiko__badge kiko__dots" fill="#2a1f4d">
          <circle cx="78" cy="30" r="3" />
          <circle cx="88" cy="20" r="4" />
          <circle cx="100" cy="8" r="6" />
        </g>
      );
    case "curious":
      return (
        <text className="kiko__badge" x="86" y="30" fontSize="30" fontWeight="800" fill="#ffc83d" stroke="#2a1f4d" strokeWidth="1.5">
          ?
        </text>
      );
    case "happy":
      return (
        <g className="kiko__badge kiko__sparkle" fill="#ffc83d" stroke="#2a1f4d" strokeWidth="1">
          <path d="M88 8 l3 8 8 3 -8 3 -3 8 -3 -8 -8 -3 8 -3z" />
          <path d="M16 20 l2 5 5 2 -5 2 -2 5 -2 -5 -5 -2 5 -2z" />
        </g>
      );
    case "concerned":
      return (
        <path className="kiko__badge kiko__drop" d="M92 18 q8 12 0 18 q-8 -6 0 -18z" fill="#8ecbff" />
      );
  }
}

export function KikoMascot({ mood }: { mood: KikoMood }) {
  return (
    <figure className="kiko" data-mood={mood} data-testid="kiko-mascot">
      <div className="kiko__stage">
        <img
          className="kiko__img"
          src={kikoImage}
          width={160}
          height={160}
          alt={`Kiko ${MOOD_LABEL[mood].toLowerCase()} görünüyor`}
        />
        <svg className="kiko__overlay" viewBox="0 0 120 120" aria-hidden="true">
          <MoodBadge mood={mood} />
        </svg>
      </div>
      <figcaption className="kiko__mood">{MOOD_LABEL[mood]}</figcaption>
    </figure>
  );
}
