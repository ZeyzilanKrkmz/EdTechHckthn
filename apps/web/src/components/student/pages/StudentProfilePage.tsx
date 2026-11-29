import type { StudentTwin } from "../../../api/types";
import { label } from "../../../features/content/labels";
import { twinStory } from "../../../features/kiko/twinVoice";
import { ROUTES } from "../../../features/navigation/studentRoutes";
import { STATUS_LABEL, TOPIC_LABEL } from "../../../features/teacher/evidence";
import { initialsOf } from "../../../features/twin/level";
import { isGuideDone, useGuideProgress } from "../../../features/universe/guideProgress";
import { universeHud } from "../../../features/universe/progress";
import { derivePlanets } from "../../../features/universe/state";
import { FactList, LearningCanvas, ProfileSummary, ProgressBar, RowItem, RowList, SectionCard } from "../../../ui";
import { PageHeading } from "../PageHeading";
import { TactileButton } from "../TactileButton";
import { SealBadge } from "../universe/SealBadge";
import { TwinStory } from "../universe/TwinStory";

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
      <SectionCard id="sprofile-name" title={twin.name} testId="student-profile">
        <div className="stack">
          <ProfileSummary
            initials={initialsOf(twin.name)}
            name={`Seviye ${hud.level.level} · ${hud.level.title}`}
            detail={`${twin.grade}. sınıf`}
          />
          <ProgressBar label="Seviye ilerlemen (yalnızca bağımsız puan)" value={hud.level.progress} max={100} tone="success" />
          <FactList
            facts={[
              { label: "Kapı mührü", value: <SealBadge seal={hud.seal} showHint /> },
              { label: "Anahtarlar", value: `${hud.keysEarned}/${hud.keysTotal}`, testId: "profile-keys" },
              { label: "Görevler", value: `${hud.questsDone}/${hud.quests.length}`, testId: "profile-quests" },
              { label: "Kiko'nun enerjisi", value: `${hud.energy}/100` },
            ]}
          />
        </div>
      </SectionCard>

      <SectionCard id="sprofile-topics" title="Konu durumların">
        <div className="stack">
          <RowList label="Konu durumların">
            {topics.map(([topic, m]) => (
              <RowItem
                key={topic}
                testId={`profile-topic-${topic}`}
                title={label(TOPIC_LABEL, topic)}
                meta={label(STATUS_LABEL, m.status)}
              >
                Tek başıma {m.independent_score}/100 · yardımla {m.assisted_score}/100
              </RowItem>
            ))}
          </RowList>
          <p>
            Tek başına puanı yalnızca kendi çözdüğün görevler artırır. Yardımla puanı, ipucu ve rehberle yaptıklarını gösterir.
          </p>
        </div>
      </SectionCard>

      <TwinStory story={twinStory(twin)} />
      <div>
        <TactileButton href={`#${ROUTES.universe}`} icon="planet" variant="secondary">
          Evren'e dön
        </TactileButton>
      </div>
    </LearningCanvas>
  );
}
