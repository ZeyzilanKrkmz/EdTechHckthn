import { motion, useReducedMotion } from "motion/react";
import type { ReactNode } from "react";

/** Short vertical transition. Text stays fully opaque in every frame, so contrast never drops. */
export function PageTransition({ routeKey, children }: { routeKey: string; children: ReactNode }) {
  const reduced = useReducedMotion();
  return (
    <motion.div
      key={routeKey}
      initial={reduced ? false : { y: 4 }}
      animate={{ y: 0 }}
      transition={{ duration: reduced ? 0 : 0.2, ease: [0.22, 1, 0.36, 1] }}
    >
      {children}
    </motion.div>
  );
}
