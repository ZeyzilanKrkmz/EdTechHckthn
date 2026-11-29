import { useEffect, useState } from "react";
import { playVoice, stopVoice, subscribeVoice } from "./player";
import { synthesize } from "./speechClient";

/** "Listen to Kiko". Never autoplays. */
export function useKikoVoice() {
  const [playingId, setPlayingId] = useState<number | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const unsubscribe = subscribeVoice(setPlayingId);
    return () => {
      unsubscribe();
      stopVoice(); // leaving the page silences Kiko
    };
  }, []);

  const toggle = (id: number, text: string) => {
    setFailed(false);
    if (playingId === id) stopVoice();
    else playVoice(id, () => synthesize(text)).catch(() => setFailed(true));
  };

  return { playingId, failed, toggle };
}
