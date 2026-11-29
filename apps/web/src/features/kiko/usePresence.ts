import { useCallback, useEffect, useReducer, useRef, useState } from "react";
import type { KikoChatApi } from "../chat/useKikoChat";
import { phraseFor } from "./phrases";
import { INITIAL_PRESENCE, PRESENCE_CAPTION, presenceReducer, speakingMs, type PresenceMode } from "./presence";

/** Typing counts as "paused" after this long without a keystroke. */
const PAUSE_MS = 1800;
const BEAT_MS = 1100;
const CHEER_MS = 3000;

export interface KikoPresenceApi {
  mode: PresenceMode;
  caption: string;
  /** The Kiko text being "spoken" right now (drives the typewriter reveal); null when nobody is speaking. */
  speaking: { id: number; text: string; ms: number } | null;
  /** Kiko's short approved expression for the current mode (null when he stays quiet). */
  phrase: string | null;
  /** Handlers for the answer box: they only report interaction signals, never the content. */
  box: { onFocus: () => void; onBlur: () => void; onInput: (chars: number) => void };
}

/**
 * Connects the pure presence reducer to the real chat: keystroke signals from the answer box and
 * send / reply / failure / completion signals from the chat state. All timers are cleaned up.
 */
export function useKikoPresence(chat: KikoChatApi): KikoPresenceApi {
  const [state, dispatch] = useReducer(presenceReducer, INITIAL_PRESENCE);
  const pauseTimer = useRef<number | undefined>(undefined);
  const settleTimer = useRef<number | undefined>(undefined);
  const spoken = useRef<Partial<Record<PresenceMode, number>>>({});
  const previous = useRef({ sending: false, state: chat.state, completed: false });

  useEffect(
    () => () => {
      window.clearTimeout(pauseTimer.current);
      window.clearTimeout(settleTimer.current);
    },
    [],
  );

  const settleAfter = useCallback((ms: number) => {
    window.clearTimeout(settleTimer.current);
    settleTimer.current = window.setTimeout(() => dispatch({ type: "settle" }), ms);
  }, []);

  const lastKiko = [...chat.messages].reverse().find((m) => m.role === "kiko");
  const lastKikoText = lastKiko?.text;

  // chat signals: send, reply, failure
  useEffect(() => {
    const was = previous.current;
    if (chat.isSending && !was.sending && !chat.isOpening) dispatch({ type: "send" });
    if (!chat.isSending && was.sending) {
      if (chat.failure) {
        dispatch({ type: "fail" });
        settleAfter(CHEER_MS);
      } else if (lastKikoText) {
        dispatch({ type: "reply", progressed: chat.state !== was.state });
        // speaking first, then (if the student moved the simulation forward) a short pleased beat
        settleAfter(speakingMs(lastKikoText) + 200);
      }
    }
    previous.current = { ...was, sending: chat.isSending, state: chat.state };
  }, [chat.isSending, chat.isOpening, chat.failure, chat.state, lastKikoText, settleAfter]);

  // after the speaking beat Kiko may show a pleased beat; settle again to rest
  useEffect(() => {
    if (state.mode === "encouraging") settleAfter(BEAT_MS);
  }, [state.mode, settleAfter]);

  // the evidence was created
  // no cheering when the evidence says the misconception is not resolved yet
  const completed = chat.evaluation.isSuccess && chat.resolved !== false;
  useEffect(() => {
    if (completed && !previous.current.completed) {
      dispatch({ type: "complete" });
      settleAfter(CHEER_MS);
    }
    previous.current = { ...previous.current, completed };
  }, [completed, settleAfter]);

  const box: KikoPresenceApi["box"] = {
    onFocus: () => dispatch({ type: "focus" }),
    onBlur: () => {
      window.clearTimeout(pauseTimer.current);
      dispatch({ type: "blur" });
    },
    onInput: (chars) => {
      dispatch({ type: "input", chars });
      window.clearTimeout(pauseTimer.current);
      if (chars > 0) pauseTimer.current = window.setTimeout(() => dispatch({ type: "pause" }), PAUSE_MS);
    },
  };

  const speaking =
    state.mode === "speaking" && lastKiko
      ? { id: lastKiko.id, text: lastKiko.text, ms: speakingMs(lastKiko.text) }
      : null;

  // one phrase per entry into a mode; the counter rotates the list and never repeats the last phrase
  const [phrase, setPhrase] = useState<string | null>(null);
  useEffect(() => {
    const count = spoken.current[state.mode] ?? 0;
    const next = phraseFor(state.mode, count);
    if (next) spoken.current[state.mode] = count + 1;
    setPhrase(next);
  }, [state.mode]);

  return { mode: state.mode, caption: PRESENCE_CAPTION[state.mode], speaking, phrase, box };
}
