/** One shared player: only one Kiko voice at a time, and recording can silence it. */
type Listener = (playingId: number | null) => void;

let audio: HTMLAudioElement | null = null;
let url: string | null = null;
let current: number | null = null;
const listeners = new Set<Listener>();

function set(id: number | null) {
  current = id;
  listeners.forEach((l) => l(id));
}

export function stopVoice() {
  audio?.pause();
  audio = null;
  if (url) URL.revokeObjectURL(url);
  url = null;
  set(null);
}

export async function playVoice(id: number, load: () => Promise<Blob>) {
  stopVoice();
  set(id);
  try {
    const blob = await load();
    if (current !== id) return; // stopped or replaced while loading
    url = URL.createObjectURL(blob);
    audio = new Audio(url);
    audio.onended = stopVoice;
    await audio.play();
  } catch (error) {
    if (current === id) stopVoice();
    throw error;
  }
}

export function subscribeVoice(listener: Listener) {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}
