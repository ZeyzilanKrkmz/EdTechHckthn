import { motion, useReducedMotion, type TargetAndTransition } from "motion/react";
import { useEffect, useState } from "react";
import kikoImage from "../../assets/mascot/kiko.jpeg";
import type { PresenceMode } from "../../features/kiko/presence";
import type { KikoPresenceApi } from "../../features/kiko/usePresence";
import "./KikoPresence.css";

const LOOP = { repeat: Infinity, ease: "easeInOut" } as const;

/**
 * One motion per mode, transform only. Looping motions (hearing, speaking) are gentle and stop the
 * moment the mode changes; reduced motion removes every movement and keeps the caption.
 */
function motionFor(mode: PresenceMode): { animate: TargetAndTransition } {
  switch (mode) {
    case "listening":
      // leans toward the answer box
      return { animate: { rotate: -5, scale: 1.04, y: 2, transition: { duration: 0.32 } } };
    case "hearing":
      // small nods while the student types
      return { animate: { rotate: -4, y: [2, 5, 2], transition: { ...LOOP, duration: 1.3 } } };
    case "thinking":
      return { animate: { rotate: 6, y: 0, scale: 1, transition: { duration: 0.3 } } };
    case "speaking":
      return { animate: { rotate: 0, y: [0, -3, 0, -2, 0], transition: { ...LOOP, duration: 0.9 } } };
    case "encouraging":
      return { animate: { scale: [1, 1.12, 1], rotate: [0, -4, 0], transition: { duration: 0.8 } } };
    case "reassuring":
      return { animate: { rotate: [0, -3, 3, 0], transition: { duration: 1.2 } } };
    case "cheering":
      return { animate: { y: [0, -12, 0, -7, 0], scale: [1, 1.1, 1, 1.05, 1], transition: { duration: 1.1 } } };
    default:
      return { animate: { rotate: 0, y: 0, scale: 1, transition: { duration: 0.4 } } };
  }
}

/**
 * Kiko as a live listener during the simulation. The caption is a quiet visual status
 * (not a live region): the conversation itself is announced by the guidance list.
 */
export function KikoPresence({ presence }: { presence: KikoPresenceApi }) {
  const reduced = useReducedMotion();
  const { animate } = motionFor(presence.mode);
  return (
    <div className="kp" data-mode={presence.mode} data-testid="kiko-presence">
      <div className="kp__stage">
        <motion.div className="kp__body" animate={reduced ? { rotate: 0, y: 0, scale: 1 } : animate}>
          <img className="kp__img" src={kikoImage} alt="" width={120} height={120} />
        </motion.div>
        {/* mode glyphs: every state is also a shape or text, never color alone */}
        {presence.mode === "thinking" && (
          <span className="kp__dots" aria-hidden="true">
            <i />
            <i />
            <i />
          </span>
        )}
        {presence.mode === "speaking" && <span className="kp__waves" aria-hidden="true" />}
        {(presence.mode === "cheering" || presence.mode === "encouraging") && (
          <span className="kp__spark" aria-hidden="true">
            ✦
          </span>
        )}
      </div>
      <div className="kp__voice">
        {/* Kiko's short approved expression: decorative (the status caption and the guidance list carry the meaning) */}
        {presence.phrase && (
          <p className="kp__phrase" aria-hidden="true" key={presence.phrase}>
            {presence.phrase}
          </p>
        )}
        <p className="kp__caption">{presence.caption}</p>
      </div>
    </div>
  );
}

/**
 * Reveals Kiko's reply letter by letter while he "speaks". Screen readers get the full text at once
 * (the partial text is aria-hidden); when speaking ends the plain text is rendered, nothing is lost.
 */
export function SpokenText({ text, speaking, ms }: { text: string; speaking: boolean; ms: number }) {
  const reduced = useReducedMotion();
  const reveal = speaking && !reduced;
  const [count, setCount] = useState(0);

  useEffect(() => {
    if (!reveal) return;
    const started = performance.now();
    const id = window.setInterval(() => {
      const progress = Math.min(1, (performance.now() - started) / ms);
      setCount(Math.ceil(text.length * progress));
      if (progress >= 1) window.clearInterval(id);
    }, 40);
    return () => window.clearInterval(id);
  }, [reveal, text, ms]);

  if (!reveal) return <p>{text}</p>;
  return (
    <>
      <p aria-hidden="true">{text.slice(0, count)}</p>
      <p className="sr-only">{text}</p>
    </>
  );
}
