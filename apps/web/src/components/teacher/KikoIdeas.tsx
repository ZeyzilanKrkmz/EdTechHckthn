import kikoImage from "../../assets/mascot/kiko.jpeg";
import type { ClassOutcomeStat } from "../../api/types";
import {
  QUIZ_TOOLS,
  TOPIC_LINKS,
  TOPIC_QUESTIONS,
  type ActivityLink,
} from "../../features/teacher/activities";
import { suggestionsFor } from "../../features/teacher/suggestions";

/** Kiko's idea box for one outcome that needs attention. Prepared texts, not a live model. */
export function KikoIdeas({ stat }: { stat: ClassOutcomeStat }) {
  const links = stat.topic ? TOPIC_LINKS[stat.topic] : [];
  const questions = stat.topic ? TOPIC_QUESTIONS[stat.topic] : [];
  return (
    <aside className="kiko-ideas" aria-label="Kiko'nun önerisi">
      <p className="kiko-ideas__head">
        <img src={kikoImage} alt="" width={48} height={48} />
        <strong>Kiko'nun önerisi</strong>
      </p>
      <ul>
        {suggestionsFor(stat).map((text) => (
          <li key={text}>{text}</li>
        ))}
      </ul>
      <Links links={[...links, ...QUIZ_TOOLS]} />
      {questions.length > 0 && (
        <details>
          <summary>Hazır sorular</summary>
          <ol>
            {questions.map((q) => (
              <li key={q.question}>
                {q.question} <em>Cevap: {q.answer}</em>
              </li>
            ))}
          </ol>
        </details>
      )}
    </aside>
  );
}

function Links({ links }: { links: readonly ActivityLink[] }) {
  return (
    <ul className="kiko-ideas__links">
      {links.map((link) => (
        <li key={link.href}>
          <a href={link.href} target="_blank" rel="noopener noreferrer">
            {link.label}
            <span className="sr-only"> (yeni sekmede açılır)</span>
          </a>
        </li>
      ))}
    </ul>
  );
}
