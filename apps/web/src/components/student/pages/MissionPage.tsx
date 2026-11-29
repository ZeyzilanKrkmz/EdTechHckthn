import { useEffect, useState } from "react";
import type { KikoMood } from "../../../api/types";
import type { KikoChatApi } from "../../../features/chat/useKikoChat";
import { type MissionView } from "../../../features/mission/fsm";
import {
  DEPTH_M,
  WATER_LABEL,
  compare,
  formatUnits,
  type Water,
} from "../../../features/mission/pressureModel";
import { ROUTES } from "../../../features/navigation/studentRoutes";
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
import { useKikoPresence } from "../../../features/kiko/usePresence";
import { scenarioFor } from "../../../features/simulation/scenarios";
import { GuidanceRail } from "../GuidanceRail";
import { PageHeading } from "../PageHeading";
import { TactileButton } from "../TactileButton";
import "./MissionPage.css";

const SCENARIO = scenarioFor("baros")!;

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
        <Tag icon="tasks">{SCENARIO.steps.length} küçük adım</Tag>
        <Tag icon="book" testId="approved-topic">Konu: {SCENARIO.topicLabel}</Tag>
      </p>
      <p className="brief__question" data-testid="mission-question">
        {SCENARIO.problem}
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
  const assisted = chat.performance === "assisted";
  // the sentence that changed Kiko's mind: the student's last message, quoted as written
  const quote = [...chat.messages].reverse().find((m) => m.role === "student")?.text;
  return (
    <EditorialFrame label="Kanıt tamamlandı" labelledBy="complete-title" testId="mission-complete">
      <div className="closing">
        <div className="closing__main">
          <h2 id="complete-title">{assisted ? "Kiko'yu ikna ettin - ipucuyla birlikte!" : "Kiko'yu ikna ettin!"}</h2>
          {quote && (
            <p data-testid="closing-quote">
              Kiko'nun fikrini değiştiren cümlen: <q>{quote}</q>. Bu cümle öğretmenine gönderildi.
            </p>
          )}
          {assisted && (
            <p data-testid="closing-assisted">
              İpucu almak öğrenmenin bir parçası. Bu kez destekle keşif puanına sayıldı. Bir dahaki sefere ipucusuz dene.
            </p>
          )}
          {!assisted && (
            <p data-testid="door-opened">
              Baros'un kapısı açıldı ve altın mührü kazandın: bunu kendi başına çözdün.
            </p>
          )}
          {change && (
            <p className="closing__score" data-testid="score-change">
              {assisted ? "Destekle keşif puanın" : "Tek başına keşif puanın şimdilik"}:{" "}
              <CountUp from={change.before ?? change.after} to={change.after} />/100
              {change.before !== null && (
                <span className="sr-only">
                  {" "}
                  ({change.before} puandan {change.after} puana yükseldi)
                </span>
              )}
            </p>
          )}
          <div className="closing__actions">
            <TactileButton href={`#${ROUTES.universe}`} icon="planet">
              Haritaya dön
            </TactileButton>
            <TactileButton href={`#${ROUTES.collection}`} variant="secondary" icon="book">
              Ne öğrendim?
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
              <p>Kiko'ya derinliğin önemini sen öğrettin.</p>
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
  const presence = useKikoPresence(chat);
  // the mission starts when the student opens it: Kiko's opening comes from the backend
  const { start } = chat;
  useEffect(() => {
    void start();
  }, [start]);
  return (
    <LearningCanvas>
      <PageHeading
        id="mission-title"
        eyebrow={SCENARIO.eyebrow}
        title={SCENARIO.title}
        subtitle={SCENARIO.lead}
      />
      <MissionBrief chat={chat} />
      <ProgressSpine
        steps={SCENARIO.steps}
        currentIndex={mission.stepIndex}
        allDone={mission.completed}
        label="Keşif yolu"
      />
      {/* Kiko is the focus: he and the answer box come first, the scene is the supporting stage */}
      <div className="split split--kiko" data-testid="mission-split">
        <div className="split__kiko">
          <GuidanceRail chat={chat} kikoMood={kikoMood} presence={presence} />
          <EvidenceComposer chat={chat} mission={mission} presence={presence} />
        </div>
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
      </div>
      {mission.completed && <EvidenceClosing chat={chat} />}
    </LearningCanvas>
  );
}
