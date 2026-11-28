import "./PlanetArt.css";

/** Original decorative illustration of planet Baros (no external asset). */
export function PlanetArt() {
  return (
    <svg className="planet-art" viewBox="0 0 480 150" aria-hidden="true" focusable="false">
      <g fill="#2a1f4d">
        <circle cx="40" cy="30" r="3" />
        <circle cx="120" cy="20" r="2" />
        <circle cx="400" cy="26" r="3" />
        <circle cx="440" cy="90" r="2" />
        <circle cx="70" cy="110" r="2" />
      </g>
      <path d="M96 100c40 22 270 22 310 0" fill="none" stroke="#2a1f4d" strokeWidth="3" strokeDasharray="2 8" strokeLinecap="round" />
      <circle cx="250" cy="82" r="58" fill="#6a49c0" stroke="#2a1f4d" strokeWidth="3" />
      <ellipse cx="228" cy="62" rx="12" ry="7" fill="#54379f" />
      <ellipse cx="274" cy="96" rx="16" ry="9" fill="#54379f" />
      <ellipse cx="236" cy="108" rx="8" ry="5" fill="#54379f" />
      <path d="M150 90c30-26 150-26 200 0" fill="none" stroke="#ffc83d" strokeWidth="9" strokeLinecap="round" />
      <path d="M150 90c30-26 150-26 200 0" fill="none" stroke="#2a1f4d" strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
}
