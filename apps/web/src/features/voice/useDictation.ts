import { useEffect, useRef, useState } from "react";
import { stopVoice } from "./player";
import { transcribe } from "./speechClient";

export type DictationState = "idle" | "starting" | "recording" | "transcribing";

const MAX_RECORDING_MS = 29000;
const REASONS: Record<string, string> = {
  NotAllowedError: "Mikrofon izni verilmedi.",
  NotFoundError: "Mikrofon bulunamadı.",
  NotReadableError: "Mikrofon başka bir uygulamada kullanılıyor olabilir.",
};

/** Speech to text for the answer box. It only hands the text over: nothing is ever sent for the student. */
export function useDictation(onText: (text: string) => void) {
  const [state, setState] = useState<DictationState>("idle");
  const [note, setNote] = useState("");
  const recorder = useRef<MediaRecorder | null>(null);
  const alive = useRef(true);
  const handler = useRef(onText);
  useEffect(() => {
    handler.current = onText;
  }, [onText]);

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      recorder.current?.stop();
    };
  }, []);

  const finish = async (blob: Blob) => {
    setState("transcribing");
    setNote("Yazıya çeviriyorum, birkaç saniye sürebilir...");
    try {
      const result = await transcribe(blob);
      if (!alive.current) return;
      if (result.accepted) {
        handler.current(result.text);
        setNote("Metni kontrol et, gerekirse düzelt, sonra gönder.");
      } else setNote(result.message ?? "Seni iyi duyamadım. Tekrar dener misin?");
    } catch {
      if (alive.current) setNote("Ses yazıya çevrilemedi. Yazarak devam edebilirsin.");
    } finally {
      if (alive.current) setState("idle");
    }
  };

  const start = async () => {
    stopVoice();
    setState("starting");
    setNote("");
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (error) {
      const name = error instanceof Error ? error.name : "";
      setNote(`${REASONS[name] ?? "Mikrofona erişilemedi."} Yazarak devam edebilirsin.`);
      setState("idle");
      return;
    }
    const release = () => stream.getTracks().forEach((t) => t.stop());
    if (!alive.current) return release();
    const chunks: Blob[] = [];
    const active = new MediaRecorder(stream);
    const limit = setTimeout(() => active.state === "recording" && active.stop(), MAX_RECORDING_MS);
    active.ondataavailable = (e) => chunks.push(e.data);
    active.onstop = () => {
      clearTimeout(limit);
      release();
      recorder.current = null;
      if (alive.current) void finish(new Blob(chunks));
    };
    recorder.current = active;
    active.start();
    setState("recording");
    setNote("Dinliyorum... Bitince mikrofona tekrar bas.");
  };

  const toggle = () => {
    if (state === "recording") recorder.current?.stop();
    else if (state === "idle") void start();
  };

  return { state, note, toggle };
}
