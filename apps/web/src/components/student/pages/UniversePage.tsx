import type { StudentTwin } from "../../../api/types";
import { twinStory } from "../../../features/kiko/twinVoice";
import { universeHud } from "../../../features/universe/progress";
import { derivePlanets, kikoPlanetId } from "../../../features/universe/state";
import { isGuideDone, useGuideProgress } from "../../../features/universe/guideProgress";
import { AnnotationRail, CanvasSplit, LearningCanvas } from "../../../ui";
import { GalaxyMap } from "../GalaxyMap";
import { PageHeading } from "../PageHeading";
import { ExplorerHud } from "../universe/ExplorerHud";
import { QuestList } from "../universe/QuestList";
import { SealCard } from "../universe/SealBadge";
import { TwinStory } from "../universe/TwinStory";

/**
 * The universe is one composition: the explorer HUD, the route map with the seal key beside it, and
 * below it the quests and Kiko's own words about what the student has and has not understood.
 */
export function UniversePage({ twin }: { twin: StudentTwin }) {
  const guideDone = isGuideDone(useGuideProgress());
  const views = derivePlanets(twin, guideDone);
  const kikoAt = kikoPlanetId(views);
  const hud = universeHud(twin, views);
  const story = twinStory(twin);

  return (
    <LearningCanvas>
      <PageHeading
        id="universe-title"
        eyebrow="Kiko'nun yolculuğu"
        title="Evren"
        subtitle="Her gezegen bir ünite. Kapıyı aç, hazineleri bul ve sıradaki gezegene yol al."
      />
      <ExplorerHud hud={hud} />
      <CanvasSplit>
        <GalaxyMap views={views} kikoAt={kikoAt} greeting={story.greeting} />
        <AnnotationRail title="Mühürler" id="seal-legend" testId="seal-legend">
          <p>Kapıyı iki yoldan biriyle açarsın: Kiko ile içeriği tamamlayarak ya da simülasyondaki problemi çözerek.</p>
          <div className="rail__seals">
            <SealCard seal="silver" legend />
            <SealCard seal="gold" legend />
          </div>
        </AnnotationRail>
      </CanvasSplit>
      <div className="universe-lower">
        <QuestList quests={hud.quests} />
        <TwinStory story={story} />
      </div>
    </LearningCanvas>
  );
}
