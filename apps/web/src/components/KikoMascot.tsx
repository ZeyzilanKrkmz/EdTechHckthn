import type { KikoMood } from "../api/types";
import { MOOD_LABEL } from "../features/kiko/moods";
import "./KikoMascot.css";

function Eyes({ mood }: { mood: KikoMood }) {
  if (mood === "happy") {
    return (
      <g className="kiko__eyes" fill="none" stroke="#10163a" strokeWidth="4" strokeLinecap="round">
        <path d="M38 56 q8 -10 16 0" />
        <path d="M66 56 q8 -10 16 0" />
      </g>
    );
  }
  const dx = mood === "thinking" ? 3 : 0;
  const dy = mood === "thinking" ? -3 : 0;
  const r = mood === "curious" ? 8 : 6;
  return (
    <g className="kiko__eyes">
      <circle cx="46" cy="56" r="11" fill="#fff" />
      <circle cx="74" cy="56" r="11" fill="#fff" />
      <circle cx={46 + dx} cy={56 + dy} r={r * 0.7} fill="#10163a" />
      <circle cx={74 + dx} cy={56 + dy} r={r * 0.7} fill="#10163a" />
    </g>
  );
}

function Brows({ mood }: { mood: KikoMood }) {
  const common = { fill: "none", stroke: "#10163a", strokeWidth: 3, strokeLinecap: "round" as const };
  if (mood === "curious") {
    return (
      <g {...common}>
        <path d="M36 38 l16 -2" />
        <path d="M68 34 l16 -4" />
      </g>
    );
  }
  if (mood === "concerned") {
    return (
      <g {...common}>
        <path d="M36 42 l16 -6" />
        <path d="M84 42 l-16 -6" />
      </g>
    );
  }
  return null;
}

function Mouth({ mood }: { mood: KikoMood }) {
  const common = { fill: "none", stroke: "#10163a", strokeWidth: 4, strokeLinecap: "round" as const };
  switch (mood) {
    case "happy":
      return <path d="M44 78 q16 18 32 0" {...common} />;
    case "concerned":
      return <path d="M46 88 q7 -8 14 0 q7 8 14 0" {...common} />;
    case "thinking":
      return <path d="M50 84 h20" {...common} />;
    default:
      return <ellipse cx="60" cy="84" rx="6" ry="7" fill="#10163a" />;
  }
}

export function KikoMascot({ mood }: { mood: KikoMood }) {
  return (
    <figure className="kiko" data-mood={mood} data-testid="kiko-mascot">
      <svg
        className="kiko__svg"
        viewBox="0 0 120 130"
        role="img"
        aria-label={`Kiko ${MOOD_LABEL[mood].toLowerCase()} görünüyor`}
      >
        <g className="kiko__body">
          <line x1="60" y1="14" x2="60" y2="28" stroke="#6ee7d8" strokeWidth="4" strokeLinecap="round" />
          <circle className="kiko__antenna" cx="60" cy="12" r="6" fill="#ffd166" />
          <ellipse cx="60" cy="68" rx="46" ry="44" fill="#6ee7d8" />
          <ellipse cx="60" cy="76" rx="34" ry="28" fill="#a9f3ea" opacity="0.55" />
          <Brows mood={mood} />
          <Eyes mood={mood} />
          <Mouth mood={mood} />
          {mood === "concerned" && (
            <path className="kiko__drop" d="M96 44 q6 10 0 14 q-6 -4 0 -14z" fill="#8ecbff" />
          )}
          {mood === "thinking" && (
            <g className="kiko__dots" fill="#f2f5ff">
              <circle cx="92" cy="22" r="3" />
              <circle cx="102" cy="14" r="4" />
              <circle cx="114" cy="6" r="5" />
            </g>
          )}
        </g>
      </svg>
      <figcaption className="kiko__mood">{MOOD_LABEL[mood]}</figcaption>
    </figure>
  );
}
