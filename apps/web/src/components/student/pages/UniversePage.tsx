import type { StudentTwin } from "../../../api/types";
import { derivePlanets, kikoPlanetId } from "../../../features/universe/state";
import { isGuideDone, useGuideProgress } from "../../../features/universe/guideProgress";
import { AnnotationRail, CanvasSplit, LearningCanvas } from "../../../ui";
import { GalaxyMap } from "../GalaxyMap";
import { PageHeading } from "../PageHeading";
import { SealCard } from "../universe/SealBadge";

/** The universe is one composition: the route map and its information strip, with the seal key beside it. */
export function UniversePage({ twin }: { twin: StudentTwin }) {
  const guideDone = isGuideDone(useGuideProgress());
  const views = derivePlanets(twin, guideDone);
  const kikoAt = kikoPlanetId(views);

  return (
    <LearningCanvas>
      <PageHeading
        id="universe-title"
        eyebrow="Kiko'nun yolculuğu"
        title="Evren"
        subtitle="Her gezegen bir ünite. Kapıyı aç, hazineleri bul ve sıradaki gezegene yol al."
      />
      <CanvasSplit>
        <GalaxyMap views={views} kikoAt={kikoAt} />
        <AnnotationRail title="Mühürler" id="seal-legend" testId="seal-legend">
          <p>Kapıyı iki yoldan biriyle açarsın: Kiko ile içeriği tamamlayarak ya da simülasyondaki problemi çözerek.</p>
          <div className="rail__seals">
            <SealCard seal="silver" legend />
            <SealCard seal="gold" legend />
          </div>
        </AnnotationRail>
      </CanvasSplit>
    </LearningCanvas>
  );
}
