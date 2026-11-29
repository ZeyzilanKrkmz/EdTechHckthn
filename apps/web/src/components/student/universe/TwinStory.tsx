import kikoImage from "../../../assets/mascot/kiko.jpeg";
import type { TwinStory as Story } from "../../../features/kiko/twinVoice";
import { Icon, RowItem, RowList } from "../../../ui";
import "./UniverseGame.css";

function Group({ title, icon, lines, testId }: { title: string; icon: "check" | "help" | "clock"; lines: readonly string[]; testId: string }) {
  if (lines.length === 0) return null;
  return (
    <div className={`twin-story__group twin-story__group--${icon}`} data-testid={testId}>
      <h3>
        <Icon name={icon} /> {title}
      </h3>
      <RowList label={title}>
        {lines.map((l) => (
          <RowItem key={l} title={l} />
        ))}
      </RowList>
    </div>
  );
}

/** Kiko tells the student's own measured state in the first person: what clicked, what did not. */
export function TwinStory({ story }: { story: Story }) {
  return (
    <section className="twin-story fx-soft" aria-labelledby="twin-story-title" data-testid="twin-story">
      <header className="twin-story__head">
        <img src={kikoImage} alt="" width={56} height={56} className="twin-story__img" />
        <div>
          <p className="twin-story__eyebrow">Dijital ikizin konuşuyor</p>
          <h2 id="twin-story-title" className="twin-story__title">
            Kiko'nun ağzından
          </h2>
        </div>
      </header>
      <p className="twin-story__intro">{story.intro}</p>
      <Group title="Öğrendiklerim" icon="check" lines={story.learned} testId="twin-learned" />
      <Group title="Kafama yatmayanlar" icon="help" lines={story.puzzling} testId="twin-puzzling" />
      <Group title="Henüz başlamadıklarım" icon="clock" lines={story.notStarted} testId="twin-notstarted" />
      {story.pace && (
        <p className="twin-story__pace" data-testid="twin-pace">
          {story.pace}
        </p>
      )}
      <p className="twin-story__note">
        Bu cümleler yalnızca görevlerinden ölçülen skorlardan ve yanılgılardan üretildi. Kiko tahmin yürütmez.
      </p>
    </section>
  );
}
