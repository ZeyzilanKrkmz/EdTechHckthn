import { SPEECH_URL } from "./speechClient";

/**
 * How the student and Kiko talk. Today both directions are text. When speech-to-text (STT) and
 * text-to-speech (TTS) arrive they plug in here: the rest of the app asks only "which channel is active"
 * and never assumes the keyboard, so nothing else changes.
 */
export interface VoiceChannel {
  /** How the student talks to Kiko. */
  input: "text" | "stt";
  /** How Kiko talks to the student. */
  output: "text" | "tts";
}

/** Speech is on only when the local speech service is configured (VITE_SPEECH_URL). */
export const CURRENT_VOICE: VoiceChannel = SPEECH_URL
  ? { input: "stt", output: "tts" }
  : { input: "text", output: "text" };

/** The microphone is shown (so the plan is visible) but stays off until STT is configured. */
export const STT_AVAILABLE = CURRENT_VOICE.input === "stt";
export const TTS_AVAILABLE = CURRENT_VOICE.output === "tts";
