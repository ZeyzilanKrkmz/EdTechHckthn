import { animate, useReducedMotion } from "motion/react";
import { useEffect, useState } from "react";

/** Counts from one number to another. With reduced motion it shows the final value at once. */
export function CountUp({ from, to }: { from: number; to: number }) {
  const reduced = useReducedMotion();
  const still = reduced || from === to;
  const [shown, setShown] = useState(from);

  useEffect(() => {
    if (still) return;
    const controls = animate(from, to, {
      duration: 1.2,
      ease: "easeOut",
      onUpdate: (v) => setShown(Math.round(v)),
    });
    return () => controls.stop();
  }, [from, to, still]);

  return <span>{still ? to : shown}</span>;
}
