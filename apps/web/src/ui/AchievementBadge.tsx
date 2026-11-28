import { Icon, type IconName } from "./Icon";
import { Tag } from "./Tag";
import "./AchievementBadge.css";

export type BadgeState = "earned" | "locked" | "preview";

const STATE_TAG = {
  earned: { tone: "success", icon: "check", text: "Kazanıldı" },
  locked: { tone: "neutral", icon: "lock", text: "Kilitli" },
  preview: { tone: "warning", icon: "clock", text: "Önizleme · yakında" },
} as const;

/** Collectible badge tile. State is a visible tag, never only a color. */
export function AchievementBadge({
  title,
  description,
  icon,
  state,
  testId,
}: {
  title: string;
  description: string;
  icon: IconName;
  state: BadgeState;
  testId?: string;
}) {
  const tag = STATE_TAG[state];
  return (
    <li className={`ui-badge ui-badge--${state}`} data-testid={testId} data-state={state}>
      <span className="ui-badge__medal" aria-hidden="true">
        <Icon name={icon} />
      </span>
      <h3 className="ui-badge__title">{title}</h3>
      <p className="ui-badge__desc">{description}</p>
      <Tag tone={tag.tone} icon={tag.icon}>
        {tag.text}
      </Tag>
    </li>
  );
}
