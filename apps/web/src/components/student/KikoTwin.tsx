import { motion, useReducedMotion } from "motion/react";
import { useEffect, useRef, useState } from "react";
import kikoImage from "../../assets/mascot/kiko.jpeg";
import "./KikoTwin.css";

type Mode = "idle" | "greet" | "cheer";

/**
 * Kiko as the student's digital twin on the universe map. Same artwork as everywhere else;
 * only the behaviour is new: it floats beside the active planet, tilts toward it, greets on
 * selection (and points at the active route) and cheers when a new planet opens.
 * It is a real button, so keyboard and screen-reader users get the same greeting.
 */
export function KikoTwin({
  left,
  top,
  planetName,
  greeting,
  celebrate,
  onPoint,
}: {
  /** Position in percent of the map stage (derived from the active planet). */
  left: number;
  top: number;
  planetName: string;
  /** What Kiko says when selected: the twin's own words about the student (falls back to the route hint). */
  greeting?: string;
  /** Flips to true for a moment when a new planet has just opened. */
  celebrate: boolean;
  /** Called when the student selects Kiko: the map selects the active planet. */
  onPoint: () => void;
}) {
  const reduced = useReducedMotion();
  const [mode, setMode] = useState<Mode>("idle");
  const [message, setMessage] = useState("");
  const timer = useRef<number | undefined>(undefined);

  useEffect(() => () => window.clearTimeout(timer.current), []);

  const say = (next: Mode, text: string, ms: number) => {
    setMode(next);
    setMessage(text);
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => {
      setMode("idle");
      setMessage("");
    }, ms);
  };

  // a planet that just opened takes priority over the greeting: derived, not stored
  const shownMode: Mode = celebrate ? "cheer" : mode;
  const shownMessage = celebrate ? "Yeni bir gezegenin yolu açıldı!" : message;

  const greet = () => {
    onPoint();
    say("greet", greeting ?? `Merhaba! Rotamız ${planetName} gezegeninden başlıyor. Birlikte keşfedelim.`, greeting ? 7000 : 4500);
  };

  // transform-only keyframes; reduced motion gets no movement at all
  const animate = reduced
    ? { rotate: 0 }
    : shownMode === "greet"
      ? { rotate: [0, -9, 7, -5, 0], x: [0, 6, 0] }
      : shownMode === "cheer"
        ? { y: [0, -14, 0, -8, 0], scale: [1, 1.12, 1, 1.06, 1] }
        : { rotate: 5, y: 0, scale: 1, x: 0 };

  return (
    <motion.button
      type="button"
      className="kiko-twin"
      style={{ left: `${left}%`, top: `${top}%` }}
      aria-label="Kiko, dijital ikizin. Seç: rotayı göstersin"
      onClick={greet}
      animate={animate}
      whileHover={reduced ? undefined : { scale: 1.1, x: 4 }}
      whileTap={reduced ? undefined : { scale: 0.96 }}
      transition={{ duration: reduced ? 0 : shownMode === "idle" ? 0.22 : 0.9, ease: [0.22, 1, 0.36, 1] }}
    >
      <span className="kiko-twin__float">
        <img className="kiko-twin__img" src={kikoImage} alt="" width={52} height={52} />
      </span>
      <span className="kiko-twin__shadow" aria-hidden="true" />
      <span className="kiko-twin__live" role="status">
        {shownMessage && <span className="kiko-twin__bubble">{shownMessage}</span>}
      </span>
    </motion.button>
  );
}
