/** Client of the local speech service (services/speech). Off unless VITE_SPEECH_URL is set. */
export const SPEECH_URL = (import.meta.env.VITE_SPEECH_URL ?? "").replace(/\/$/, "");

const TTS_TIMEOUT_MS = 20000;
const STT_TIMEOUT_MS = 60000;

export interface Transcript {
  accepted: boolean;
  text: string;
  message: string | null;
}

export async function synthesize(text: string): Promise<Blob> {
  const res = await fetch(`${SPEECH_URL}/tts`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text: text.slice(0, 500) }),
    signal: AbortSignal.timeout(TTS_TIMEOUT_MS),
  });
  if (!res.ok) throw new Error(`tts ${res.status}`);
  return res.blob();
}

export async function transcribe(audio: Blob): Promise<Transcript> {
  const form = new FormData();
  form.append("audio", audio, "kayit");
  const res = await fetch(`${SPEECH_URL}/stt`, {
    method: "POST",
    body: form,
    signal: AbortSignal.timeout(STT_TIMEOUT_MS),
  });
  if (!res.ok) throw new Error(`stt ${res.status}`);
  return (await res.json()) as Transcript;
}
