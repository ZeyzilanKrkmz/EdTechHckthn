import { useEffect, useRef, useState, type FormEvent } from "react";
import type { KikoMood } from "../../api/types";
import { useKikoChat } from "../../features/chat/useKikoChat";
import "./KikoChat.css";

interface Props {
  studentId: string;
  onMoodChange?: (mood: KikoMood | null) => void;
}

export function KikoChat({ studentId, onMoodChange }: Props) {
  const chat = useKikoChat(studentId);
  const [draft, setDraft] = useState("");
  const logRef = useRef<HTMLOListElement>(null);

  useEffect(() => {
    onMoodChange?.(chat.mood);
  }, [chat.mood, onMoodChange]);

  useEffect(() => {
    // Scroll only the log itself; scrollIntoView would also scroll the whole page on load.
    const log = logRef.current;
    if (log && chat.messages.length > 1) log.scrollTop = log.scrollHeight;
  }, [chat.messages.length]);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (chat.send(draft)) setDraft("");
  };

  const taskLabel = chat.performance === "independent" ? "Bağımsız görev" : "Destekli görev";

  return (
    <section className="chat card" aria-labelledby="chat-title">
      <header className="chat__header">
        <h2 id="chat-title">Kiko ile Derin Deniz görevi</h2>
        <span className={`tag tag--${chat.performance}`} data-testid="task-label">
          {taskLabel}
        </span>
      </header>

      {chat.fallbackUsed && (
        <p className="status chat__fallback" data-testid="fallback-badge">
          Yedek mod: Kiko hazır akışla devam ediyor, görevin sürüyor.
        </p>
      )}

      <ol ref={logRef} className="chat__log" tabIndex={0} aria-label="Sohbet" aria-live="polite">
        {chat.messages.map((m) => (
          <li key={m.id} className={`bubble bubble--${m.role}`} data-role={m.role}>
            <span className="bubble__who">{m.role === "kiko" ? "Kiko" : "Sen"}</span>
            <p>{m.text}</p>
          </li>
        ))}
        {chat.isSending && (
          <li className="bubble bubble--kiko">
            <span className="bubble__who">Kiko</span>
            <p>Kiko düşünüyor...</p>
          </li>
        )}
      </ol>

      {chat.failure && (
        <div className="status status--error" role="alert">
          <p>
            {chat.failure === "timeout"
              ? "Kiko biraz geç kaldı. Görevin kayıtlı, tekrar deneyebilirsin."
              : "Mesajın gönderilemedi. Görevin kayıtlı, tekrar deneyebilirsin."}
          </p>
          <button className="btn" onClick={chat.retry} disabled={chat.isSending}>
            Tekrar dene
          </button>
        </div>
      )}

      {chat.done ? (
        <div className="status" role="status">
          {chat.evaluation.isPending && <p>Kiko kanıtını hazırlıyor...</p>}
          {chat.evaluation.isSuccess && (
            <p>Harika! Kanıtın öğretmenine gönderildi, skorun güncellendi. Öğretmenin inceleyecek.</p>
          )}
          {chat.evaluation.isError && (
            <>
              <p>Kanıt şu an hazırlanamadı. Görevin kayıtlı, tekrar deneyebilirsin.</p>
              <button className="btn" onClick={chat.evaluation.retry}>
                Tekrar dene
              </button>
            </>
          )}
        </div>
      ) : (
        <form className="chat__form" onSubmit={submit}>
          <label htmlFor="chat-input" className="chat__label">
            Cevabını yaz
          </label>
          <textarea
            id="chat-input"
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            rows={2}
            maxLength={500}
            readOnly={chat.isSending}
            aria-busy={chat.isSending}
          />
          <button className="btn" type="submit" disabled={chat.isSending || !draft.trim()}>
            {chat.isSending ? "Gönderiliyor..." : "Gönder"}
          </button>
        </form>
      )}
    </section>
  );
}
