import { useEffect, useRef, useState, type FormEvent } from "react";
import type { KikoChatApi } from "../../features/chat/useKikoChat";
import { Button, Card, StatusMessage } from "../../ui";
import "./KikoChat.css";

function ChatBubble({ role, children }: { role: "kiko" | "student"; children: string }) {
  return (
    <li className={`bubble bubble--${role}`} data-role={role}>
      <span className="bubble__who">{role === "kiko" ? "Kiko" : "Sen"}</span>
      <p>{children}</p>
    </li>
  );
}

function ChatComposer({
  chat,
  draft,
  setDraft,
}: {
  chat: KikoChatApi;
  draft: string;
  setDraft: (v: string) => void;
}) {
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (chat.send(draft)) setDraft("");
  };
  return (
    <form className="composer" onSubmit={submit}>
      <label htmlFor="chat-input" className="composer__label">
        Cevabını yaz
      </label>
      <textarea
        id="chat-input"
        className="ui-input"
        value={draft}
        onChange={(e) => setDraft(e.target.value)}
        rows={2}
        maxLength={500}
        readOnly={chat.isSending}
        aria-busy={chat.isSending}
      />
      <Button type="submit" icon="arrow" disabled={chat.isSending || !draft.trim()}>
        {chat.isSending ? "Gönderiliyor..." : "Gönder"}
      </Button>
    </form>
  );
}

/** Chat state lives in the portal so the conversation survives tab changes. */
export function KikoChat({ chat }: { chat: KikoChatApi }) {
  const [draft, setDraft] = useState("");
  const logRef = useRef<HTMLOListElement>(null);

  useEffect(() => {
    // Scroll only the log itself; scrollIntoView would also scroll the whole page on load.
    const log = logRef.current;
    if (log && chat.messages.length > 1) log.scrollTop = log.scrollHeight;
  }, [chat.messages.length]);

  return (
    <Card labelledBy="chat-title" className="chat">
      <h2 id="chat-title" className="chat__title">
        Kiko ile konuş
      </h2>

      {chat.fallbackUsed && (
        <div data-testid="fallback-badge">
          <StatusMessage kind="info">
            Yedek mod: Kiko hazır akışla devam ediyor, görevin sürüyor.
          </StatusMessage>
        </div>
      )}

      <ol ref={logRef} className="chat__log" tabIndex={0} aria-label="Sohbet" aria-live="polite">
        {chat.messages.map((m) => (
          <ChatBubble key={m.id} role={m.role}>
            {m.text}
          </ChatBubble>
        ))}
        {chat.isSending && (
          <li className="bubble bubble--kiko">
            <span className="bubble__who">Kiko</span>
            <p>Kiko düşünüyor...</p>
          </li>
        )}
      </ol>

      {chat.failure && (
        <StatusMessage kind="error" onRetry={chat.retry} retryDisabled={chat.isSending}>
          {chat.failure === "timeout"
            ? "Kiko biraz geç kaldı. Görevin kayıtlı, tekrar deneyebilirsin."
            : "Mesajın gönderilemedi. Görevin kayıtlı, tekrar deneyebilirsin."}
        </StatusMessage>
      )}

      {chat.done ? (
        <>
          {chat.evaluation.isPending && (
            <StatusMessage kind="loading">Kiko kanıtını hazırlıyor...</StatusMessage>
          )}
          {chat.evaluation.isError && (
            <StatusMessage kind="error" onRetry={chat.evaluation.retry}>
              Kanıt şu an hazırlanamadı. Görevin kayıtlı, tekrar deneyebilirsin.
            </StatusMessage>
          )}
        </>
      ) : (
        <ChatComposer chat={chat} draft={draft} setDraft={setDraft} />
      )}
    </Card>
  );
}
