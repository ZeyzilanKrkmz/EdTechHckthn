import { useEffect, useRef } from "react";
import type { KikoMood } from "../../api/types";
import type { KikoChatApi } from "../../features/chat/useKikoChat";
import { MOOD_LABEL } from "../../features/kiko/moods";
import type { KikoPresenceApi } from "../../features/kiko/usePresence";
import { useKikoVoice } from "../../features/voice/useKikoVoice";
import { TTS_AVAILABLE } from "../../features/voice/voiceChannel";
import { Icon, StatusMessage } from "../../ui";
import { KikoPresence, SpokenText } from "./KikoPresence";
import { KikoToken } from "./KikoToken";
import "../../ui/stage/stage.css";
import "./GuidanceRail.css";

/**
 * Kiko's guidance as notes on a vertical rail (not a chat window).
 * The latest Kiko question is large; older notes are quiet. Kiko's face appears only beside it.
 */
export function GuidanceRail({
  chat,
  kikoMood,
  presence,
}: {
  chat: KikoChatApi;
  kikoMood: KikoMood;
  /** When given, Kiko listens and speaks live (presence mechanism); without it the rail is static. */
  presence?: KikoPresenceApi;
}) {
  const listRef = useRef<HTMLOListElement>(null);
  const voice = useKikoVoice();

  useEffect(() => {
    // Scroll only the list itself; scrollIntoView would also scroll the whole page on load.
    const list = listRef.current;
    if (list && chat.messages.length > 1) list.scrollTop = list.scrollHeight;
  }, [chat.messages.length]);

  const lastKiko = chat.messages.reduce((acc, m, i) => (m.role === "kiko" ? i : acc), -1);

  return (
    <section className="gr guidance" aria-labelledby="chat-title" data-testid="guidance-rail">
      <h2 id="chat-title" className="gr__title">
        Kiko rehberliği
      </h2>
      {presence && <KikoPresence presence={presence} />}
      <p className="gr__mood" data-testid="mission-mood" data-mood={kikoMood}>
        Kiko şu an: <strong>{MOOD_LABEL[kikoMood].toLowerCase()}</strong>
      </p>

      {chat.fallbackUsed && (
        <div data-testid="fallback-badge">
          <StatusMessage kind="info">
            Yedek mod: Kiko hazır akışla devam ediyor, görevin sürüyor.
          </StatusMessage>
        </div>
      )}

      <ol ref={listRef} className="gr__list guidance__list" tabIndex={0} aria-label="Rehberlik notları" aria-live="polite">
        {chat.messages.map((m, i) => {
          const active = i === lastKiko && !chat.isSending;
          return (
            <li
              key={m.id}
              className={`gr__item gr__item--${m.role}${active ? " gr__item--active" : ""}`}
              data-role={m.role}
            >
              <span className="gr__who">
                {active && <KikoToken size={26} />}
                {m.role === "kiko" ? "Kiko" : "Sen"}
              </span>
              <SpokenText text={m.text} speaking={presence?.speaking?.id === m.id} ms={presence?.speaking?.ms ?? 0} />
              {TTS_AVAILABLE && m.role === "kiko" && (
                <button
                  type="button"
                  className="gr__listen"
                  aria-pressed={voice.playingId === m.id}
                  aria-label={voice.playingId === m.id ? "Durdur" : "Dinle"}
                  title={voice.playingId === m.id ? "Durdur" : "Kiko'yu dinle (yapay zekâ sesi)"}
                  onClick={() => voice.toggle(m.id, m.text)}
                >
                  <Icon name={voice.playingId === m.id ? "stop" : "volume"} />
                </button>
              )}
            </li>
          );
        })}
        {chat.isSending && (
          <li className="gr__item gr__item--kiko gr__item--active">
            <span className="gr__who">
              <KikoToken size={26} /> Kiko
            </span>
            <p>{chat.messages.length === 0 ? "Kiko hazırlanıyor, bu biraz sürebilir..." : "Kiko düşünüyor, bu biraz sürebilir..."}</p>
          </li>
        )}
      </ol>
      {TTS_AVAILABLE && (
        <p className="gr__mood" role="status">
          {voice.failed ? "Ses çalınamadı, metinden devam edebilirsin." : ""}
        </p>
      )}
    </section>
  );
}
