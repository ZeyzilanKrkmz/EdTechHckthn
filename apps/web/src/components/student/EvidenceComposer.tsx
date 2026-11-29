import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import type { KikoChatApi } from "../../features/chat/useKikoChat";
import type { MissionView } from "../../features/mission/fsm";
import {
  HELP_LABEL,
  HELP_NOTE,
  HELP_STARTERS,
  SENTENCE_STARTERS,
  STARTERS_NOTE,
  starterHelpEnabled,
} from "../../features/mission/starters";
import type { KikoPresenceApi } from "../../features/kiko/usePresence";
import { useDictation } from "../../features/voice/useDictation";
import { STT_AVAILABLE } from "../../features/voice/voiceChannel";
import { Button, IconButton, StatusMessage, TagList, TextAreaField, useToast } from "../../ui";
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
  const [helpOpen, setHelpOpen] = useState(false);
  // set when a help starter was put into the box; it counts only if the sent text still carries it
  const helpInserted = useRef(false);
  const helpOn = starterHelpEnabled();
  const input = useRef<HTMLTextAreaElement>(null);
  const evaluating = chat.evaluation.isPending;
  const toast = useToast();
  // speech only fills the box; the student reads, corrects and sends
  const dictation = useDictation((text) =>
    setDraft((d) => [d.trim(), text].filter(Boolean).join(" ").slice(0, 500)),
  );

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

  const sendDraft = (): boolean => {
    const usedHelp =
      helpInserted.current && HELP_STARTERS.some((h) => draft.trim().startsWith(h.replace(/\s*\.\.\.$/, "")));
    const sent = chat.send(draft, false, usedHelp);
    if (sent) {
      setDraft("");
      helpInserted.current = false;
    }
    return sent;
  };

  const submit = (e: FormEvent) => {
    e.preventDefault();
    sendDraft();
  };

  /** Enter sends, Shift+Enter adds a line. Ignored while composing text (IME) or while sending. */
  const onEnter = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key !== "Enter" || e.shiftKey || e.nativeEvent.isComposing) return;
    e.preventDefault();
    if (draft.trim() && !chat.isSending) sendDraft();
  };

  /** A starter only fills the box and moves the cursor there: nothing is sent. */
  const applyStarter = (starter: string, help = false) => {
    setDraft(starter);
    helpInserted.current = help;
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

      {chat.restarted && (
        <StatusMessage kind="info" testId="chat-restarted">
          Görev yeniden başladı. Kiko'nun sorusunu yanıtlayabilirsin.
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
          <TagList label="Cümle başlatıcılar">
            {SENTENCE_STARTERS.map((s) => (
              <Button key={s} variant="secondary" icon="plus" onClick={() => applyStarter(s)} disabled={chat.isSending}>
                {s}
              </Button>
            ))}
          </TagList>
          {helpOn && (
            <div className="starter-help" data-testid="starter-help">
              <Button
                variant="ghost"
                icon="help"
                aria-expanded={helpOpen}
                aria-controls="help-starters"
                onClick={() => setHelpOpen((v) => !v)}
                disabled={chat.isSending}
              >
                {HELP_LABEL}
              </Button>
              <p className="starter-help__note" data-testid="starter-help-note">
                {HELP_NOTE}
              </p>
              {helpOpen && (
                <div id="help-starters">
                  <TagList label="Yardım cümle başlatıcıları">
                    {HELP_STARTERS.map((s) => (
                      <Button
                        key={s}
                        variant="secondary"
                        icon="plus"
                        onClick={() => applyStarter(s, true)}
                        disabled={chat.isSending}
                      >
                        {s}
                      </Button>
                    ))}
                  </TagList>
                </div>
              )}
            </div>
          )}
          <TextAreaField
            label="Cevabını yaz"
            textareaRef={input}
            value={draft}
            onChange={(value) => {
              setDraft(value);
              presence?.box.onInput(value.length);
            }}
            onFocus={presence?.box.onFocus}
            onBlur={presence?.box.onBlur}
            onKeyDown={onEnter}
            rows={3}
            maxLength={500}
            readOnly={chat.isSending}
            busy={chat.isSending}
            describedBy="starters-note"
          />
          <p id="starters-note" className="composer__note" data-testid="starters-note">
            {STARTERS_NOTE}
          </p>
          <div className="composer__actions">
            <span className="composer__count" aria-live="off">
              {draft.length}/500
            </span>
            <IconButton
              icon="mic"
              className="composer__mic"
              disabled={
                !STT_AVAILABLE || chat.isSending || dictation.state === "starting" || dictation.state === "transcribing"
              }
              pressed={STT_AVAILABLE ? dictation.state === "recording" : undefined}
              label={
                !STT_AVAILABLE
                  ? "Sesle anlat (yakında)"
                  : dictation.state === "recording"
                    ? "Kaydı bitir"
                    : "Sesle anlat"
              }
              title={STT_AVAILABLE ? "Sesle anlat" : "Sesle anlatma yakında"}
              onClick={dictation.toggle}
            />
            <TactileButton type="submit" icon="send" loading={chat.isSending} disabled={!draft.trim()}>
              {chat.isSending ? "Gönderiliyor..." : "Yanıtı gönder"}
            </TactileButton>
          </div>
          {STT_AVAILABLE && (
            <p className="composer__note" role="status">
              {dictation.note}
            </p>
          )}
        </form>
      )}
    </section>
  );
}
