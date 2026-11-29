/**
 * Kiko's presence during the simulation: how he behaves while the student talks to him.
 *
 * Principle: the client reacts only to INTERACTION SIGNALS (the student focused the box, is typing,
 * paused, sent, Kiko is answering). It never judges what the student wrote: understanding is the
 * backend's job and arrives as `kiko_mood` / `state` in the reply. So Kiko can look attentive and
 * alive without the UI ever deciding (or pretending to decide) whether an answer is right.
 *
 * This file is a pure reducer: same state + same event = same result, easy to test and to replace.
 */
export type PresenceMode =
  /** Nobody is talking: calm, gentle idle. */
  | "idle"
  /** The student is in the answer box but has typed nothing yet: Kiko turns toward them. */
  | "listening"
  /** The student is typing: Kiko nods, small attentive reactions. */
  | "hearing"
  /** The student sent a message: Kiko is thinking (dots, still). */
  | "thinking"
  /** Kiko is answering: talking motion while the reply is revealed. */
  | "speaking"
  /** The student made visible progress (the simulation moved on): a short pleased reaction. */
  | "encouraging"
  /** Something went wrong (timeout, error): Kiko stays warm and tells the student nothing is lost. */
  | "reassuring"
  /** The evidence was created: a short celebration. */
  | "cheering";

export interface PresenceState {
  mode: PresenceMode;
  /** The answer box has keyboard focus. */
  focused: boolean;
  /** Number of characters currently in the answer box. */
  chars: number;
  /** The last reply moved the simulation forward: a short pleased beat follows the speaking. */
  pleased: boolean;
  /** Typing has paused. Remembered even while Kiko is busy, so he does not resume "hearing" a silent box. */
  paused: boolean;
}

export type PresenceEvent =
  | { type: "focus" }
  | { type: "blur" }
  | { type: "input"; chars: number }
  /** The student stopped typing for a moment (debounced by the hook). */
  | { type: "pause" }
  | { type: "send" }
  /** Kiko's reply arrived. `progressed` = the simulation state moved forward with it. */
  | { type: "reply"; progressed: boolean }
  /** The reply was fully shown (the speaking animation is over). */
  | { type: "settle" }
  | { type: "fail" }
  | { type: "complete" };

export const INITIAL_PRESENCE: PresenceState = { mode: "idle", focused: false, chars: 0, pleased: false, paused: false };

/** Where Kiko goes when nothing special is happening. */
function resting(s: Pick<PresenceState, "focused" | "chars" | "paused">): PresenceMode {
  if (!s.focused) return "idle";
  return s.chars > 0 && !s.paused ? "hearing" : "listening";
}

/** Modes that must not be interrupted by typing events (Kiko finishes his sentence first). */
const BUSY: ReadonlySet<PresenceMode> = new Set(["thinking", "speaking", "encouraging", "cheering"]);

export function presenceReducer(state: PresenceState, event: PresenceEvent): PresenceState {
  switch (event.type) {
    case "focus": {
      const next = { ...state, focused: true };
      return BUSY.has(state.mode) ? next : { ...next, mode: resting(next) };
    }
    case "blur": {
      const next = { ...state, focused: false };
      return BUSY.has(state.mode) ? next : { ...next, mode: "idle" };
    }
    case "input": {
      const next = { ...state, chars: event.chars, paused: false };
      return BUSY.has(state.mode) ? next : { ...next, mode: resting(next) };
    }
    case "pause": {
      // typing paused: Kiko keeps listening (no interruption, no prompt)
      if (BUSY.has(state.mode) || !state.focused) return { ...state, paused: true };
      return { ...state, mode: "listening", paused: true };
    }
    case "send":
      // the box is emptied by the composer; Kiko starts thinking
      return { ...state, chars: 0, mode: "thinking" };
    case "reply":
      return { ...state, mode: "speaking", pleased: event.progressed };
    case "settle":
      // after speaking: a pleased beat if the student moved the simulation forward, then rest
      if (state.mode === "speaking") {
        return state.pleased ? { ...state, mode: "encouraging", pleased: false } : { ...state, mode: resting(state) };
      }
      return state.mode === "encouraging" || state.mode === "cheering" || state.mode === "reassuring"
        ? { ...state, mode: resting(state) }
        : state;
    case "fail":
      return { ...state, mode: "reassuring" };
    case "complete":
      return { ...state, mode: "cheering" };
  }
}

/**
 * How long Kiko "talks" for a reply of this length (typewriter reveal + talking motion).
 * Short replies are quick, long ones stay under 2.6 s so the student never waits to read.
 */
export function speakingMs(text: string): number {
  return Math.min(2600, Math.max(700, text.length * 18));
}

/** Short visible caption per mode (also read by screen readers as a quiet status, never as a live alert). */
export const PRESENCE_CAPTION: Record<PresenceMode, string> = {
  idle: "Kiko seninle",
  listening: "Kiko seni dinliyor",
  hearing: "Kiko dinliyor, devam et",
  thinking: "Kiko düşünüyor",
  speaking: "Kiko konuşuyor",
  encouraging: "Kiko etkilendi",
  reassuring: "Kiko burada, hiçbir şey kaybolmadı",
  cheering: "Kiko çok mutlu",
};
