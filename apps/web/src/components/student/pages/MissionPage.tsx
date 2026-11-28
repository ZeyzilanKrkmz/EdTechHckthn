import { useState } from "react";
import type { KikoMood } from "../../../api/types";
import type { KikoChatApi } from "../../../features/chat/useKikoChat";
import { MISSION_STEPS, type MissionView } from "../../../features/mission/fsm";
import {
  DEPTH_M,
  WATER_LABEL,
  compare,
  formatUnits,
  type Water,
} from "../../../features/mission/pressureModel";
import { ROUTES, planetPath } from "../../../features/navigation/studentRoutes";
import { BAROS_TREASURES } from "../../../features/universe/treasures";
import {
  CountUp,
  EditorialFrame,
  ExperimentStage,
  Icon,
  LearningCanvas,
  ProgressSpine,
  Tag,
} from "../../../ui";
import { DeepSeaPressureScene } from "../DeepSeaPressureScene";
import { EvidenceComposer } from "../EvidenceComposer";
import { GuidanceRail } from "../GuidanceRail";
import { PageHeading } from "../PageHeading";
import { TactileButton } from "../TactileButton";
import "./MissionPage.css";

const MISSION_QUESTION =
  "Dar ve 50 metre derin A Kuyusu mu, geniş ve 10 metre derin B Gölü mü denizaltı için daha riskli?";

/** Context first: the question, who answers it and how long it takes. */
function MissionBrief({ chat }: { chat: KikoChatApi }) {
  const independent = chat.performance === "independent";
  return (
    <div className="brief">
      <p className="brief__tags">
        <Tag tone={independent ? "brand" : "warning"} icon={independent ? "bolt" : "star"} testId="task-label">
          {independent ? "Bağımsız görev" : "Destekli görev"}
        </Tag>
        <Tag icon="clock">≈ 5 dk</Tag>
        <Tag icon="tasks">{MISSION_STEPS.length} küçük adım</Tag>
      </p>
      <p className="brief__question" data-testid="mission-question">
        {MISSION_QUESTION}
      </p>
    </div>
  );
}

function WaterToggle({ water, onChange }: { water: Water; onChange: (w: Water) => void }) {
  return (
    <div className="water">
      <span className="water__label" id="water-label">
        Su türü
      </span>
      <div className="water__group" role="group" aria-labelledby="water-label">
        {(Object.keys(WATER_LABEL) as Water[]).map((w) => (
          <button
            key={w}
            type="button"
            className="water__btn"
            aria-pressed={water === w}
            onClick={() => onChange(w)}
          >
            {WATER_LABEL[w]}
          </button>
        ))}
      </div>
    </div>
  );
}

/** The same values as text: the drawing carries them visually, this keeps them readable for everyone. */
function Readout({ view, water }: { view: MissionView; water: Water }) {
  const result = compare(water);
  return (
    <dl className="sr-only" data-testid="readout">
      <div>
        <dt>A Kuyusu</dt>
        <dd>
          {view.scene.showDepthMarks ? `${DEPTH_M.well} m derin` : "dar kuyu"}
          {view.scene.showDensityControl && `, göreli basınç ${formatUnits(result.well)} birim`}
        </dd>
      </div>
      <div>
        <dt>B Gölü</dt>
        <dd>
          {view.scene.showDepthMarks ? `${DEPTH_M.lake} m derin` : "geniş göl"}
          {view.scene.showDensityControl && `, göreli basınç ${formatUnits(result.lake)} birim`}
        </dd>
      </div>
    </dl>
  );
}

/** Two bars on a ruled section. It never writes the conclusion: the student explains it. */
function Comparison({ water }: { water: Water }) {
  const result = compare(water);
  return (
    <section className="compare" aria-labelledby="compare-title" data-testid="comparison">
      <h2 id="compare-title">Göreli basınç karşılaştırması ({WATER_LABEL[water].toLowerCase()})</h2>
      <ul>
        <li>
          <span>A Kuyusu</span>
          <span className="compare__bar" aria-hidden="true">
            <span style={{ width: `${result.wellShare * 100}%` }} />
          </span>
          <strong>{formatUnits(result.well)}</strong>
        </li>
        <li>
          <span>B Gölü</span>
          <span className="compare__bar" aria-hidden="true">
            <span style={{ width: `${result.lakeShare * 100}%` }} />
          </span>
          <strong>{formatUnits(result.lake)}</strong>
        </li>
      </ul>
      <p>Karşılaştırmayı kendi cümlenle açıkla: neden bu fark var?</p>
    </section>
  );
}

const FOUND_CARD = BAROS_TREASURES[0].card;

/** The closing of the mission: evidence recorded, door opened, one discovery. Sober, no fireworks. */
function EvidenceClosing({ chat }: { chat: KikoChatApi }) {
  const change = chat.scoreChange;
  return (
    <EditorialFrame label="Kanıt tamamlandı" labelledBy="complete-title" testId="mission-complete">
      <div className="closing">
        <div className="closing__main">
          <h2 id="complete-title">Sandık açıldı!</h2>
          <p>Harika! Kanıtın öğretmenine gönderildi, skorun güncellendi. Öğretmenin inceleyecek.</p>
          <p data-testid="door-opened">
            Baros'un kapısı açıldı ve altın mührü kazandın: bunu kendi başına çözdün.
          </p>
          {change && (
            <p className="closing__score" data-testid="score-change">
              Bağımsız keşif puanın: <CountUp from={change.before ?? change.after} to={change.after} />/100
              {change.before !== null && (
                <span className="sr-only">
                  {" "}
                  ({change.before} puandan {change.after} puana yükseldi)
                </span>
              )}
            </p>
          )}
          <div className="closing__actions">
            <TactileButton href={`#${planetPath("baros")}`} icon="planet">
              Baros'a dön
            </TactileButton>
            <TactileButton href={`#${ROUTES.collection}`} variant="secondary" icon="trophy">
              Koleksiyonumu gör
            </TactileButton>
          </div>
          <p className="closing__teacher">
            <a href="#/ogretmen/kanitlar">Öğretmen görünümünü aç</a>
          </p>
        </div>
        <div className="closing__side">
          <div className="closing__badge" data-testid="new-badge">
            <span className="closing__medal" aria-hidden="true">
              <Icon name="trophy" />
            </span>
            <div>
              <h3>Derin Deniz Kaşifi</h3>
              <p>Basıncın derinliğe bağlı olduğunu kendi başına açıkladın.</p>
              <Tag tone="success" icon="check">
                Kazanıldı
              </Tag>
            </div>
          </div>
          <div className="closing__found" data-testid="found-card">
            <h3 id="found-card-title">Keşif kartı: {FOUND_CARD.title}</h3>
            <p>{FOUND_CARD.text}</p>
          </div>
        </div>
      </div>
    </EditorialFrame>
  );
}

interface Props {
  chat: KikoChatApi;
  /** Everything on this screen is derived from this single view (see features/mission/fsm.ts). */
  mission: MissionView;
  kikoMood: KikoMood;
}

/**
 * Reading order: context, then the experiment, then thinking with Kiko, then the evidence.
 * The experiment stage is the largest thing on the screen.
 */
export function MissionPage({ chat, mission, kikoMood }: Props) {
  const [water, setWater] = useState<Water>("fresh");
  const [enlarged, setEnlarged] = useState(false);
  return (
    <LearningCanvas>
      <PageHeading
        id="mission-title"
        eyebrow="Hazine görevi · Baros Gezegeni"
        title="A Kuyusu mu, B Gölü mü?"
        subtitle="Sandığı açmak için düşün, dene, açıkla."
      />
      <MissionBrief chat={chat} />
      <ProgressSpine
        steps={MISSION_STEPS}
        currentIndex={mission.stepIndex}
        allDone={mission.completed}
        label="Keşif yolu"
      />
      <div className="split" data-testid="mission-split">
        <div className="split__stage">
          <div className={enlarged ? "stage-cap stage-cap--open" : "stage-cap"}>
            <ExperimentStage caption="Göreli model: basınç yoğunluk × derinlik ile orantılıdır. Sayılar mutlak değil, karşılaştırma içindir.">
              <DeepSeaPressureScene stage={mission.stage} scene={mission.scene} water={water} />
            </ExperimentStage>
            <button
              type="button"
              className="stage-cap__toggle"
              aria-expanded={enlarged}
              onClick={() => setEnlarged((v) => !v)}
            >
              <Icon name="image" />
              {enlarged ? "Görseli küçült" : "Görseli büyüt"}
            </button>
          </div>
          {mission.scene.showDensityControl && <WaterToggle water={water} onChange={setWater} />}
          <Readout view={mission} water={water} />
          {mission.scene.showComparison && <Comparison water={water} />}
        </div>
        <GuidanceRail chat={chat} kikoMood={kikoMood} />
      </div>
      <EvidenceComposer chat={chat} mission={mission} />
      {mission.completed && <EvidenceClosing chat={chat} />}
    </LearningCanvas>
  );
}
