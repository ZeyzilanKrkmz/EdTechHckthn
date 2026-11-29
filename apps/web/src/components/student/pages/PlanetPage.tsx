import type { StudentTwin } from "../../../api/types";
import { useGuideProgress, isGuideDone } from "../../../features/universe/guideProgress";
import { PLANETS, planetById } from "../../../features/universe/planets";
import { derivePlanets } from "../../../features/universe/state";
import { deriveTreasures } from "../../../features/universe/treasures";
import { Card, StatusMessage } from "../../../ui";
import { BarosMap } from "../BarosMap";
import { PageHeading } from "../PageHeading";
import { PlanetArtwork } from "../PlanetArtwork";
import { DoorPanel } from "../universe/DoorPanel";
import { SealBadge } from "../universe/SealBadge";
import { TreasureGrid } from "../universe/TreasureGrid";

/** A planet = one unit. Door (two keys), treasure chests and the zones inside it. */
export function PlanetPage({ twin, planetId }: { twin: StudentTwin; planetId: string }) {
  const progress = useGuideProgress();
  const views = derivePlanets(twin, isGuideDone(progress));
  const view = views.find((v) => v.def.id === planetId);
  const def = planetById(planetId);
  if (!view || !def) {
    return <StatusMessage kind="error">Bu gezegen bulunamadı.</StatusMessage>;
  }

  const guideSteps = Math.max(0, ...Object.values(progress));
  const next = views[PLANETS.findIndex((p) => p.id === planetId) + 1];

  return (
    <div className="stack">
      <PageHeading
        id="baros-title"
        eyebrow={`${def.unit} ünitesi`}
        title={`${def.name} Gezegeni`}
        subtitle="Kapıyı aç, hazineleri bul ve sıradaki gezegene yol al."
        actions={<SealBadge seal={view.seal} />}
      />
      <PlanetArtwork id={planetId} size={160} />
      <DoorPanel view={view} guideSteps={guideSteps} />
      {view.doorOpen && next && (
        <StatusMessage kind={next.status === "next" ? "success" : "info"} testId="next-planet">
          Sıradaki gezegen: {next.def.name} ({next.def.unit}).{" "}
          {next.status === "next"
            ? "Yolu açıldı, çok yakında ziyaret edebilirsin."
            : "Yolu, öğretmenin bu konuyu onaylamasından sonra açılır."}
        </StatusMessage>
      )}
      <section aria-labelledby="chests-title" className="stack stack--tight">
        <h2 id="chests-title">Hazine sandıkları</h2>
        <TreasureGrid treasures={deriveTreasures(twin)} />
      </section>
      <Card labelledBy="zones-title">
        <h2 id="zones-title">Gezegenin bölgeleri</h2>
        <BarosMap twin={twin} />
      </Card>
    </div>
  );
}
