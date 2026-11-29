import { motion, useReducedMotion } from "motion/react";
import { useEffect, useState } from "react";
import { useKikoWelcome } from "../../features/kiko/welcome";
import { Button, IconButton, useMediaQuery } from "../../ui";
import { KikoToken } from "./KikoToken";
import "./KikoWelcome.css";

/** First-visit delay: the page settles first, then Kiko introduces himself. */
const SHOW_DELAY_MS = 800;

/**
 * Kiko's introduction as a speech bubble tied to his avatar (not a system toast).
 * It never covers the main content (it sits in a corner), stays until the student closes it,
 * is announced politely, and does not return after being dismissed (versioned localStorage key).
 */
export function KikoWelcome({ studentId }: { studentId: string }) {
  const welcome = useKikoWelcome(studentId);
  const reduced = useReducedMotion();
  const [delayed, setDelayed] = useState(false);
  // phones get the short text so the bubble stays small and never covers the task
  const compact = useMediaQuery("(max-width: 560px)");

  useEffect(() => {
    if (!welcome.unseen) return;
    const t = window.setTimeout(() => setDelayed(true), SHOW_DELAY_MS);
    return () => window.clearTimeout(t);
  }, [welcome.unseen]);

  const visible = welcome.open || (welcome.unseen && delayed);

  return (
    <div className="kiko-welcome" aria-live="polite">
      {visible && (
        <motion.section
          className="kiko-welcome__bubble"
          aria-labelledby="kiko-welcome-title"
          data-testid="kiko-welcome"
          initial={reduced ? false : { y: 16, scale: 0.97 }}
          animate={{ y: 0, scale: 1 }}
          transition={{ duration: reduced ? 0 : 0.24, ease: [0.22, 1, 0.36, 1] }}
        >
          <div className="kiko-welcome__head">
            <KikoToken size={44} />
            <h2 id="kiko-welcome-title">Merhaba, ben Kiko!</h2>
            <IconButton icon="close" label="Kiko'nun mesajını kapat" className="kiko-welcome__close" onClick={welcome.dismiss} />
          </div>
          {compact ? (
            <p>
              Öğrenme yolculuğundaki dijital ikizinim. Cevapları senin yerine vermem; düşünmene, keşfetmene ve
              ilerlemeni görmene yardım ederim.
            </p>
          ) : (
            <>
              <p>
                Bu öğrenme yolculuğunda senin eğitimdeki dijital ikizinim. Neleri merak ettiğini, hangi konularda
                güçlendiğini ve nerelerde desteğe ihtiyaç duyduğunu seninle birlikte keşfedeceğim.
              </p>
              <p>Cevapları senin yerine vermeyeceğim; doğru soruları bulmana yardım edeceğim.</p>
            </>
          )}
          <Button icon="check" onClick={welcome.dismiss}>
            Birlikte keşfedelim
          </Button>
        </motion.section>
      )}
    </div>
  );
}
