import type { Quest } from "../../../features/universe/progress";
import { Icon, Tag } from "../../../ui";
import { TactileButton } from "../TactileButton";
import "./UniverseGame.css";

/** Three quests with a visible reward each. Done quests keep their place so the whole path stays readable. */
export function QuestList({ quests }: { quests: readonly Quest[] }) {
  const firstOpen = quests.findIndex((q) => !q.done);
  return (
    <section className="quests fx-soft" aria-labelledby="quests-title" data-testid="quest-list">
      <h2 id="quests-title" className="quests__title">
        Görevlerin
      </h2>
      <ol className="quests__list">
        {quests.map((q, i) => (
          <li
            key={q.id}
            className={`quest${q.done ? " quest--done" : ""}${i === firstOpen ? " quest--next" : ""}`}
            data-testid={`quest-${q.id}`}
            data-done={q.done}
          >
            <span className="quest__mark" aria-hidden="true">
              {q.done ? <Icon name="check" /> : i + 1}
            </span>
            <div className="quest__body">
              <h3 className="quest__name">{q.title}</h3>
              <p className="quest__detail">{q.detail}</p>
              <Tag tone={q.done ? "success" : "warning"} icon={q.done ? "check" : "star"}>
                {q.done ? "Tamamlandı" : "Ödül"}: {q.reward}
              </Tag>
            </div>
            {!q.done && (
              <TactileButton href={q.href} variant={i === firstOpen ? "primary" : "secondary"} icon="arrow">
                Başla: {q.title}
              </TactileButton>
            )}
          </li>
        ))}
      </ol>
    </section>
  );
}
