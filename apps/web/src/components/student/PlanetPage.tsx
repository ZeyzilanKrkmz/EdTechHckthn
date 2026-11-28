import type { StudentTwin } from "../../api/types";
import { PageHeader } from "../../ui";
import { BarosMap } from "./BarosMap";
import { PlanetArt } from "./PlanetArt";

export function PlanetPage({ twin }: { twin: StudentTwin }) {
  return (
    <div className="stack">
      <PageHeader
        id="baros-title"
        eyebrow="Keşif haritası"
        title="Baros Gezegeni"
        subtitle="Üç bölgeyi sırayla keşfet. Bir bölgeyi bitirince sis dağılır ve yenisi açılır."
      />
      <PlanetArt />
      <BarosMap twin={twin} />
    </div>
  );
}
