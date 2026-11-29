import { GUIDE_STEPS } from "../../../features/universe/guide";
import type { PlanetView } from "../../../features/universe/state";
import { ROUTES, guidePath } from "../../../features/navigation/studentRoutes";
import { Card, Icon, ProgressBar, StatusMessage, Tag } from "../../../ui";
import { TactileButton } from "../TactileButton";
import { SealBadge } from "./SealBadge";
import "./DoorPanel.css";

interface Props {
  view: PlanetView;
  /** Finished steps of the best guided content (0..3). */
  guideSteps: number;
}

function GuideKey({ view, guideSteps }: Props) {
  const earned = view.keys.guide;
  return (
    <li className="key" data-testid="key-guide" data-earned={earned}>
      <h3 className="key__title">
        <Icon name="book" /> Rehber anahtarı
      </h3>
      <p>Kiko'nun rehberliğinde sana uygun içeriği 3 küçük adımda tamamla.</p>
      <ProgressBar label="Rehber adımların" value={guideSteps} max={GUIDE_STEPS.length} tone="accent" />
      {earned ? (
        <Tag tone="success" icon="check">
          Kazanıldı · gümüş mühür
        </Tag>
      ) : (
        <TactileButton href={`#${guidePath(view.def.id)}`} variant="secondary" icon="play">
          {guideSteps > 0 ? "Rehberli yola devam et" : "Rehberli yolu başlat"}
        </TactileButton>
      )}
    </li>
  );
}

function ProofKey({ view }: { view: PlanetView }) {
  const earned = view.keys.proof;
  return (
    <li className="key" data-testid="key-proof" data-earned={earned}>
      <h3 className="key__title">
        <Icon name="bolt" /> Kanıt anahtarı
      </h3>
      <p>Derin Deniz'deki gerçek hayat problemini kendi başına çöz.</p>
      {earned ? (
        <Tag tone="success" icon="check">
          Kazanıldı · altın mühür
        </Tag>
      ) : (
        <TactileButton href={`#${ROUTES.mission}`} icon="arrow">
          Simülasyona git
        </TactileButton>
      )}
    </li>
  );
}

/** The planet's door and its two keys. Either key opens it; the seal says how. */
export function DoorPanel({ view, guideSteps }: Props) {
  return (
    <Card tone={view.doorOpen ? "success" : "plain"} labelledBy="door-title" testId="door-panel">
      <div className="door__head">
        <h2 id="door-title" className="door__title">
          Gezegenin kapısı
        </h2>
        <SealBadge seal={view.seal} showHint />
      </div>
      <StatusMessage kind={view.doorOpen ? "success" : "info"}>
        {view.doorOpen
          ? "Kapı açıldı! Kiko sıradaki gezegene yol alabilir."
          : "Kapı kilitli. İki anahtardan birini kazanırsan açılır."}
      </StatusMessage>
      <ul className="door__keys">
        <GuideKey view={view} guideSteps={guideSteps} />
        <ProofKey view={view} />
      </ul>
      <p className="door__note">
        İkisinden biri kapıyı açar. Rehberle açarsan gümüş, kendi başına açarsan altın mühür kazanırsın.
        Bağımsız puanın yalnızca kendi başına çözdüğünde artar.
      </p>
    </Card>
  );
}
