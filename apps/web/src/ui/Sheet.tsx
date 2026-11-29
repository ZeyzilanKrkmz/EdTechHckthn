import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { useRef, type ReactNode } from "react";
import { Icon } from "./Icon";
import { useFocusTrap } from "./useFocusTrap";
import "./Sheet.css";

/**
 * Accessible side drawer (modal dialog): title + description are required for screen readers,
 * Escape and the backdrop close it, Tab stays inside, focus returns to the opener.
 */
export function Sheet({
  open,
  onClose,
  title,
  description,
  children,
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  description: string;
  children: ReactNode;
}) {
  const reduced = useReducedMotion();
  const panel = useRef<HTMLDivElement>(null);
  useFocusTrap(panel, open, onClose);
  const duration = reduced ? 0 : 0.22;
  return (
    <AnimatePresence>
      {open && (
        <motion.div
          className="sheet"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration }}
        >
          <div className="sheet__backdrop" onClick={onClose} aria-hidden="true" />
          <motion.div
            ref={panel}
            className="sheet__panel"
            role="dialog"
            aria-modal="true"
            aria-labelledby="sheet-title"
            aria-describedby="sheet-description"
            initial={{ x: "-100%" }}
            animate={{ x: 0 }}
            exit={{ x: "-100%" }}
            transition={{ duration, ease: [0.22, 1, 0.36, 1] }}
          >
            <div className="sheet__head">
              <div>
                <h2 id="sheet-title" className="sheet__title">{title}</h2>
                <p id="sheet-description" className="sr-only">{description}</p>
              </div>
              <button type="button" className="icon-btn" onClick={onClose} aria-label="Menüyü kapat">
                <Icon name="close" />
              </button>
            </div>
            <div className="sheet__body">{children}</div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
