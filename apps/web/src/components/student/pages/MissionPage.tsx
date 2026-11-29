import { useEffect, useState } from "react";
import type { KikoMood } from "../../../api/types";
import type { KikoChatApi } from "../../../features/chat/useKikoChat";
import { type MissionView } from "../../../features/mission/fsm";
import {
  DEPTH_M,
  WATER_LABEL,
  compare,
  formatUnits,
  type Fill,
  type Water,
  FRESH_AND_SALT,
  SAME_WATER,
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

/** The same values as text: the drawing carries them visually, this keeps them readable for everyone. */
function Readout({ view, fill }: { view: MissionView; fill: Fill }) {
  const result = compare(fill);
  const water = (w: Water) => (view.scene.showDensity ? `, ${WATER_LABEL[w].toLowerCase()}` : "");
  const pressure = (n: number) => (view.scene.showNumbers ? `, göreli basınç ${formatUnits(n)} birim` : "");
  return (
    <dl className="sr-only" data-testid="readout">
      <div>
        <dt>Geniş tank</dt>
        <dd>
          {view.scene.showDepthMarks ? `${DEPTH_M.wide} m su` : "geniş tank"}
          {water(fill.wide)}
          {pressure(result.wide)}
        </dd>
      </div>
      <div>
        <dt>Dar tank</dt>
        <dd>
          {view.scene.showDepthMarks ? `${DEPTH_M.narrow} m su` : "dar tank"}
          {water(fill.narrow)}
          {pressure(result.narrow)}
        </dd>
      </div>
    </dl>
  );
}

/** Two bars on a ruled section. It never writes the conclusion: the student explains it. */
function Comparison({ fill }: { fill: Fill }) {
  const result = compare(fill);
  return (
    <section className="compare" aria-labelledby="compare-title" data-testid="comparison">
      <h2 id="compare-title">Göreli basınç karşılaştırması</h2>
      <ul>
        <li>
          <span>
            Geniş tank · {WATER_LABEL[fill.wide].toLowerCase()}
          </span>
          <span className="compare__bar" aria-hidden="true">
            <span style={{ width: `${result.wideShare * 100}%` }} />
          </span>
          <strong>{formatUnits(result.wide)}</strong>
        </li>
        <li>
          <span>
            Dar tank · {WATER_LABEL[fill.narrow].toLowerCase()}
          </span>
          <span className="compare__bar" aria-hidden="true">
            <span style={{ width: `${result.narrowShare * 100}%` }} />
          </span>
          <strong>{formatUnits(result.narrow)}</strong>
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
  // the evidence says Kiko is not convinced yet: no success wording, no door, no badge, no discovery card
  const unresolved = chat.resolved === false;
  // the sentence recorded as evidence (what the teacher sees). Older stored sessions have none: then
  // the student's last message stands in for it.
  const quote =
    chat.evidenceQuote ?? [...chat.messages].reverse().find((m) => m.role === "student")?.text;
  return (
    <EditorialFrame
      label={unresolved ? "Kanıt gönderildi" : "Kanıt tamamlandı"}
      labelledBy="complete-title"
      testId="mission-complete"
    >
      <div className={unresolved ? "closing closing--single" : "closing"}>
        <div className="closing__main">
          <h2 id="complete-title">
            {unresolved
              ? "Kanıtın öğretmenine gitti"
              : assisted
                ? "Kiko'yu ikna ettin - ipucuyla birlikte!"
                : "Kiko'yu ikna ettin!"}
          </h2>
          {quote && (
            <p data-testid="closing-quote">
              {unresolved ? "Kanıt olarak gönderilen cümlen" : "Kiko'nun fikrini değiştiren cümlen"}: <q>{quote}</q>
              {/[.!?…]$/.test(quote.trim()) ? "" : "."} Bu cümle öğretmenine gönderildi.
            </p>
          )}
          {unresolved && (
            <p data-testid="not-resolved">
              Kiko henüz tam ikna olmadı. Öğretmenin kanıtını inceleyecek.
            </p>
          )}
          {chat.messages.length === 0 && (
            <p data-testid="already-done">
              <Tag tone="success" icon="check">
                Tamamlandı
              </Tag>{" "}
              Bu görevi daha önce tamamladın. Kanıtın öğretmenine gitti.
            </p>
          )}
          {assisted && !unresolved && (
            <p data-testid="closing-assisted">
              İpucu almak öğrenmenin bir parçası. Bu kez destekle keşif puanına sayıldı. Bir dahaki sefere ipucusuz dene.
            </p>
          )}
          {!assisted && !unresolved && (
            <p data-testid="door-opened">
              Baros'un kapısı açıldı ve altın mührü kazandın: bunu kendi başına çözdün.
            </p>
          )}
          {change && (
            <p className="closing__score" data-testid="score-change">
              {assisted ? "Destekle keşif puanın" : "Tek başına keşif puanın şimdilik"}:{" "}
              <CountUp from={change.before ?? change.after} to={change.after} />/100
              {change.before !== null && change.after > change.before && (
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
        {!unresolved && (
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
        )}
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
  const [enlarged, setEnlarged] = useState(false);
  // guess first, then observe: the stage stays in fog until the student's first answer (S2-06)
  // (keyed on the student's messages only: the real backend already leaves misconception_present on the opening turn)
  const fogged = mission.stage !== "completed" && !chat.messages.some((m) => m.role === "student");
  const fill = mission.scene.showDensity ? FRESH_AND_SALT : SAME_WATER;
  const presence = useKikoPresence(chat);
  // the mission starts when the student opens it: Kiko's opening comes from the backend
  const { start } = chat;
  // a finished task never opens a new session: the closing card is shown instead
  const { completed } = mission;
  useEffect(() => {
    if (!completed) void start();
  }, [start, completed]);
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
            <ExperimentStage caption="Göreli model: sayılar mutlak değil, yalnız karşılaştırma içindir.">
              <DeepSeaPressureScene stage={mission.stage} scene={mission.scene} fill={fill} fogged={fogged} />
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
          <Readout view={mission} fill={fill} />
          {mission.scene.showComparison && <Comparison fill={fill} />}
        </div>
      </div>
      {mission.completed && <EvidenceClosing chat={chat} />}
    </LearningCanvas>
  );
}
