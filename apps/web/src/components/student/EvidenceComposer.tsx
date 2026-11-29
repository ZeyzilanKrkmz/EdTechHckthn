import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import type { KikoChatApi } from "../../features/chat/useKikoChat";
import type { MissionView } from "../../features/mission/fsm";
import { SENTENCE_STARTERS, STARTERS_NOTE } from "../../features/mission/starters";
import type { KikoPresenceApi } from "../../features/kiko/usePresence";
import { STT_AVAILABLE } from "../../features/voice/voiceChannel";
import { Icon, StatusMessage, useToast } from "../../ui";
import { TactileButton } from "./TactileButton";
import "./EvidenceComposer.css";

/**
 * Where the student builds the evidence: the answer box, calm sentence starters and one action.
 * It lives under the stage (not in a box of its own); the label is always visible.
 */
export function EvidenceComposer({
  chat,
  mission,
  presence,
}: {
  chat: KikoChatApi;
  mission: MissionView;
  /** Reports interaction signals (focus, typing) so Kiko can listen; it never receives the text. */
  presence?: KikoPresenceApi;
}) {
  const [draft, setDraft] = useState("");
  const input = useRef<HTMLTextAreaElement>(null);
  const evaluating = chat.evaluation.isPending;
  const toast = useToast();

  // Toast feedback when the reply arrives. Failures stay as the inline alert below (one announcement, not two).
  const wasSending = useRef(false);
  const wasOpening = useRef(false);
  useEffect(() => {
    // the opening request is Kiko speaking first: no toast and no focus change for it
    if (wasSending.current && !chat.isSending && !chat.failure && !wasOpening.current) {
      toast.show("success", "Yanıtın Kiko'ya ulaştı. Şimdi birlikte düşünelim.");
      // keyboard flow: the next answer can be typed right away
      input.current?.focus();
    }
    wasSending.current = chat.isSending;
    wasOpening.current = chat.isOpening;
  }, [chat.isSending, chat.isOpening, chat.failure, toast]);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (chat.send(draft)) setDraft("");
  };

  /** Enter sends, Shift+Enter adds a line. Ignored while composing text (IME) or while sending. */
  const onEnter = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key !== "Enter" || e.shiftKey || e.nativeEvent.isComposing) return;
    e.preventDefault();
    if (draft.trim() && !chat.isSending && chat.send(draft)) setDraft("");
  };

  /** A starter only fills the box and moves the cursor there: nothing is sent. */
  const applyStarter = (starter: string) => {
    setDraft(starter);
    input.current?.focus();
  };

  if (mission.completed) return null;

  return (
    <section className="composer-area fx-soft fx-border" aria-labelledby="composer-title" data-testid="composer-area">
      <header className="composer-area__head">
        <h2 id="composer-title" className="composer-area__title">
          Kanıt oluştur
        </h2>
        <p className="composer-area__lead">Düşünceni kendi cümlelerinle yaz. Kiko cevabı vermez, soruyla yol gösterir.</p>
      </header>

      {chat.failure && (
        <StatusMessage kind="error" onRetry={chat.retry} retryDisabled={chat.isSending}>
          {chat.failure === "timeout"
            ? "Kiko biraz geç kaldı. Yazdığın mesaj kayıtlı, tekrar deneyebilirsin."
            : "Mesajın gönderilemedi. Yazdığın mesaj kayıtlı, tekrar deneyebilirsin."}
        </StatusMessage>
      )}

      {chat.evaluation.isError && (
        <StatusMessage kind="error" onRetry={chat.evaluation.retry}>
          Kanıt şu an hazırlanamadı. Görevin kayıtlı, tekrar deneyebilirsin.
        </StatusMessage>
      )}

      {mission.canEvaluate || evaluating ? (
        <div className="composer-area__evaluate" data-testid="evaluate-panel">
          <p>Kiko değerlendirmeye hazır. Hazır olduğunda kanıtını sen gönder; öğretmenin inceleyecek.</p>
          <TactileButton
            icon="check"
            onClick={chat.evaluation.run}
            disabled={evaluating}
            testId="evaluate-button"
          >
            {evaluating ? "Kiko kanıtını hazırlıyor..." : "Öğrenme kanıtımı değerlendir"}
          </TactileButton>
        </div>
      ) : (
        <form className="composer" onSubmit={submit}>
          <p className="composer__label" id="starters-label">
            Cümle başlatıcılar
          </p>
          <ul className="starters" aria-labelledby="starters-label">
            {SENTENCE_STARTERS.map((s, i) => (
              <li key={s}>
                <button
                  type="button"
                  className={`starter starter--${i % 3}`}
                  onClick={() => applyStarter(s)}
                  disabled={chat.isSending}
                >
                  <Icon name="plus" />
                  <span>{s}</span>
                </button>
              </li>
            ))}
          </ul>
          <label htmlFor="chat-input" className="composer__label">
            Cevabını yaz
          </label>
          <textarea
            id="chat-input"
            ref={input}
            className="ui-input"
            value={draft}
            onChange={(e) => {
              setDraft(e.target.value);
              presence?.box.onInput(e.target.value.length);
            }}
            onFocus={presence?.box.onFocus}
            onBlur={presence?.box.onBlur}
            onKeyDown={onEnter}
            rows={3}
            maxLength={500}
            readOnly={chat.isSending}
            aria-busy={chat.isSending}
            aria-describedby="starters-note"
          />
          <p id="starters-note" className="composer__note" data-testid="starters-note">
            {STARTERS_NOTE}
          </p>
          <div className="composer__actions">
            <span className="composer__count" aria-live="off">
              {draft.length}/500
            </span>
            {/* speech-to-text will plug in here; until then the microphone is visible but off */}
            <button
              type="button"
              className="icon-btn composer__mic"
              disabled={!STT_AVAILABLE}
              aria-label="Sesle anlat (yakında)"
              title="Sesle anlatma yakında"
            >
              <Icon name="mic" />
            </button>
            <TactileButton type="submit" icon="send" loading={chat.isSending} disabled={!draft.trim()}>
              {chat.isSending ? "Gönderiliyor..." : "Yanıtı gönder"}
            </TactileButton>
          </div>
        </form>
      )}
    </section>
  );
}
