import { useEffect, useRef } from "react";
import type { KikoMood } from "../../api/types";
import type { KikoChatApi } from "../../features/chat/useKikoChat";
import { MOOD_LABEL } from "../../features/kiko/moods";
import { StatusMessage } from "../../ui";
import { KikoToken } from "./KikoToken";
import "../../ui/stage/stage.css";
import "./GuidanceRail.css";

/**
 * Kiko's guidance as notes on a vertical rail (not a chat window).
 * The latest Kiko question is large; older notes are quiet. Kiko's face appears only beside it.
 */
export function GuidanceRail({ chat, kikoMood }: { chat: KikoChatApi; kikoMood: KikoMood }) {
  const listRef = useRef<HTMLOListElement>(null);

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
              <p>{m.text}</p>
            </li>
          );
        })}
        {chat.isSending && (
          <li className="gr__item gr__item--kiko gr__item--active">
            <span className="gr__who">
              <KikoToken size={26} /> Kiko
            </span>
            <p>Kiko düşünüyor, bu biraz sürebilir...</p>
          </li>
        )}
      </ol>
    </section>
  );
}
