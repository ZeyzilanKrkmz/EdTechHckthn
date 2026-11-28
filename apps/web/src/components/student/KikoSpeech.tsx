import type { ReactNode } from "react";
import { KikoToken } from "./KikoToken";
import "./KikoSpeech.css";

/** Kiko "talks" to the student: a speech bubble with the small avatar. Static text, no model output. */
export function KikoSpeech({ children }: { children: ReactNode }) {
  return (
    <div className="kiko-speech">
      <KikoToken size={44} />
      <div className="kiko-speech__bubble">
        <span className="kiko-speech__who">Kiko</span>
        <div>{children}</div>
      </div>
    </div>
  );
}
