import type { StudentTwin } from "../../../api/types";
import { label } from "../../../features/content/labels";
import { twinStory } from "../../../features/kiko/twinVoice";
import { ROUTES } from "../../../features/navigation/studentRoutes";
import { STATUS_LABEL, TOPIC_LABEL } from "../../../features/teacher/evidence";
import { initialsOf } from "../../../features/twin/level";
import { isGuideDone, useGuideProgress } from "../../../features/universe/guideProgress";
import { universeHud } from "../../../features/universe/progress";
import { derivePlanets } from "../../../features/universe/state";
import { LearningCanvas, ProgressBar } from "../../../ui";
import { PageHeading } from "../PageHeading";
import { TactileButton } from "../TactileButton";
import { SealBadge } from "../universe/SealBadge";
import { TwinStory } from "../universe/TwinStory";
import "./StudentProfilePage.css";

/** The student's own card: who they are, how far they got, and the measured data behind it. */
export function StudentProfilePage({ twin }: { twin: StudentTwin }) {
  const hud = universeHud(twin, derivePlanets(twin, isGuideDone(useGuideProgress())));
  const topics = Object.entries(twin.topic_mastery);

  return (
    <LearningCanvas>
      <PageHeading
        id="student-profile-title"
        eyebrow="Keşif kimliğin"
        title="Profilim"
        subtitle="Seviyen, anahtarların ve Kiko'nun senin için ölçtüğü her şey burada."
      />
      <section className="sprofile fx-soft" aria-labelledby="sprofile-name" data-testid="student-profile">
        <div className="sprofile__who">
          <span className="sprofile__avatar" aria-hidden="true">
            {initialsOf(twin.name)}
          </span>
          <div>
            <h2 id="sprofile-name" className="sprofile__name">
              {twin.name}
            </h2>
            <p className="sprofile__sub">
              {twin.grade}. sınıf · Seviye {hud.level.level} · {hud.level.title}
            </p>
          </div>
        </div>
        <ProgressBar label="Seviye ilerlemen (yalnızca bağımsız puan)" value={hud.level.progress} max={100} tone="success" />
        <dl className="sprofile__facts">
          <div>
            <dt>Kapı mührü</dt>
            <dd>
              <SealBadge seal={hud.seal} showHint />
            </dd>
          </div>
          <div>
            <dt>Anahtarlar</dt>
            <dd data-testid="profile-keys">
              {hud.keysEarned}/{hud.keysTotal}
            </dd>
          </div>
          <div>
            <dt>Görevler</dt>
            <dd data-testid="profile-quests">
              {hud.questsDone}/{hud.quests.length}
            </dd>
          </div>
          <div>
            <dt>Kiko'nun enerjisi</dt>
            <dd>{hud.energy}/100</dd>
          </div>
        </dl>
      </section>

      <section className="sprofile fx-soft" aria-labelledby="sprofile-topics">
        <h2 id="sprofile-topics" className="sprofile__name">
          Konu durumların
        </h2>
        <ul className="sprofile__topics">
          {topics.map(([topic, m]) => (
            <li key={topic} data-testid={`profile-topic-${topic}`}>
              <strong>{label(TOPIC_LABEL, topic)}</strong>
              <span>{label(STATUS_LABEL, m.status)}</span>
              <span>
                Tek başıma {m.independent_score}/100 · yardımla {m.assisted_score}/100
              </span>
            </li>
          ))}
        </ul>
        <p className="sprofile__note">
          Tek başına puanı yalnızca kendi çözdüğün görevler artırır. Yardımla puanı, ipucu ve rehberle yaptıklarını gösterir.
        </p>
      </section>

      <TwinStory story={twinStory(twin)} />
      <div>
        <TactileButton href={`#${ROUTES.universe}`} icon="planet" variant="secondary">
          Evren'e dön
        </TactileButton>
      </div>
    </LearningCanvas>
  );
}
