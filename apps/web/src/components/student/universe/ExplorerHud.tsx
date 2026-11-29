import type { UniverseHud } from "../../../features/universe/progress";
import { CountUp, Icon, ProgressBar, type IconName } from "../../../ui";
import "./UniverseGame.css";

function Tile({ icon, label, children, testId }: { icon: IconName; label: string; children: React.ReactNode; testId: string }) {
  return (
    <li className="hud__tile fx-soft" data-testid={testId}>
      <span className="hud__tile-icon" aria-hidden="true">
        <Icon name={icon} />
      </span>
      <span className="hud__tile-label">{label}</span>
      <strong className="hud__tile-value">{children}</strong>
    </li>
  );
}

/** The explorer's status line: title, level bar, and four numbers that move when the student does. */
export function ExplorerHud({ hud }: { hud: UniverseHud }) {
  const { level, next } = hud;
  return (
    <section className="hud fx-soft" aria-labelledby="hud-title" data-testid="explorer-hud">
      <div className="hud__top">
        <span className="hud__badge" aria-hidden="true">
          {level.level}
        </span>
        <div className="hud__who">
          <p className="hud__eyebrow">Kaşif seviyen</p>
          <h2 id="hud-title" className="hud__title">
            Seviye {level.level} · {level.title}
          </h2>
        </div>
      </div>
      <ProgressBar label="Seviye ilerlemen (yalnızca bağımsız puan)" value={level.progress} max={100} tone="success" testId="hud-level-bar" />
      <p className="hud__next" data-testid="hud-next">
        {next
          ? `${next.title} unvanına ${next.pointsLeft} bağımsız puan kaldı. Rehberle kazanılan puan seviyeni artırmaz.`
          : "En yüksek unvandasın. Tebrikler!"}
      </p>
      <ul className="hud__tiles" aria-label="Keşif sayıların">
        <Tile icon="bolt" label="Kiko'nun enerjisi" testId="hud-energy">
          <CountUp from={0} to={hud.energy} />
          <span className="hud__unit">/100</span>
        </Tile>
        <Tile icon="shield" label="Anahtar" testId="hud-keys">
          {hud.keysEarned}
          <span className="hud__unit">/{hud.keysTotal}</span>
        </Tile>
        <Tile icon="planet" label="Açık gezegen" testId="hud-planets">
          {hud.planetsOpen}
          <span className="hud__unit">/{hud.planetsTotal}</span>
        </Tile>
        <Tile icon="trophy" label="Görev" testId="hud-quests">
          {hud.questsDone}
          <span className="hud__unit">/{hud.quests.length}</span>
        </Tile>
      </ul>
    </section>
  );
}
