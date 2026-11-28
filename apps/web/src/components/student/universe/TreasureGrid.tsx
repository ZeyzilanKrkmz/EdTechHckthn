import type { TreasureState, TreasureView } from "../../../features/universe/treasures";
import { ROUTES } from "../../../features/navigation/studentRoutes";
import { Icon, Tag, type TagTone } from "../../../ui";
import { TactileButton } from "../TactileButton";
import "./TreasureGrid.css";

const STATE: Record<TreasureState, { tone: TagTone; label: string }> = {
  opened: { tone: "success", label: "Açıldı" },
  ready: { tone: "brand", label: "Açmaya hazır" },
  soon: { tone: "warning", label: "Önizleme · yakında" },
};

function Chest({ view }: { view: TreasureView }) {
  const { def, state } = view;
  const tag = STATE[state];
  return (
    <li className={`chest chest--${state}`} data-testid={`chest-${def.id}`} data-state={state}>
      <div className="chest__icon" aria-hidden="true">
        <Icon name={state === "opened" ? "star" : "lock"} />
      </div>
      <h3 className="chest__title">{def.title}</h3>
      <p className="chest__zone">{def.zoneName}</p>
      <Tag tone={tag.tone} icon={state === "opened" ? "check" : state === "soon" ? "clock" : "lock"}>
        {tag.label}
      </Tag>
      {state === "opened" && (
        <div className="chest__card" data-testid={`card-${def.id}`}>
          <h4>Keşif kartı: {def.card.title}</h4>
          <p>{def.card.text}</p>
        </div>
      )}
      {state === "ready" && (
        <>
          <p className="chest__how">Sandığı açmak için simülasyondaki problemi çöz.</p>
          <TactileButton href={`#${ROUTES.mission}`} variant="secondary" icon="arrow">
            Sandığı açmaya git
          </TactileButton>
        </>
      )}
      {state === "soon" && <p className="chest__how">Bu sandığın görevi henüz hazır değil.</p>}
    </li>
  );
}

export function TreasureGrid({ treasures }: { treasures: readonly TreasureView[] }) {
  return (
    <ul className="chests" aria-label="Hazine sandıkları">
      {treasures.map((t) => (
        <Chest key={t.def.id} view={t} />
      ))}
    </ul>
  );
}

