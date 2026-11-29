import kikoImage from "../../assets/mascot/kiko.jpeg";
import type { ClassOutcomeStat } from "../../api/types";
import {
  QUIZ_TOOLS,
  TOPIC_LINKS,
  TOPIC_QUESTIONS,
} from "../../features/teacher/activities";
import { suggestionsFor } from "../../features/teacher/suggestions";
import { Button, Card, Disclosure, RowItem, RowList, TagList } from "../../ui";
import "./KikoIdeas.css";

/** Kiko's idea box for one outcome that needs attention. Prepared texts, not a live model. */
export function KikoIdeas({ stat }: { stat: ClassOutcomeStat }) {
  const links = [...(stat.topic ? TOPIC_LINKS[stat.topic] : []), ...QUIZ_TOOLS];
  const questions = stat.topic ? TOPIC_QUESTIONS[stat.topic] : [];
  return (
    <aside aria-label="Kiko'nun önerisi">
      <Card tone="note">
        <div className="kiko-ideas__head">
          <img src={kikoImage} alt="" width={48} height={48} />
          <strong>Kiko'nun önerisi</strong>
        </div>
        <RowList label="Öneriler">
          {suggestionsFor(stat).map((text) => (
            <RowItem key={text} title={text} />
          ))}
        </RowList>
        <TagList label="Etkinlik bağlantıları">
          {links.map((link) => (
            <Button key={link.href} variant="secondary" href={link.href}>
              {link.label}
            </Button>
          ))}
        </TagList>
        {questions.length > 0 && (
          <Disclosure summary="Hazır sorular">
            <RowList ordered label="Hazır sorular">
              {questions.map((q) => (
                <RowItem key={q.question} title={q.question}>
                  <em>Cevap: {q.answer}</em>
                </RowItem>
              ))}
            </RowList>
          </Disclosure>
        )}
      </Card>
    </aside>
  );
}
