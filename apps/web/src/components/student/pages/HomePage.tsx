import type { StudentTwin } from "../../../api/types";
import { deriveZones } from "../../../features/baros/zones";
import { PREVIEW_BADGES } from "../../../features/baros/badges";
import { SAME_WATER } from "../../../features/mission/pressureModel";
import { deriveMission } from "../../../features/mission/fsm";
import { ROUTES, planetPath } from "../../../features/navigation/studentRoutes";
import { masteryOf } from "../../../features/twin/mastery";
import {
  EditorialFrame,
  EvidenceRail,
  LearningCanvas,
  ProgressSpine,
  SectionCard,
  Tag,
} from "../../../ui";
import { DeepSeaPressureScene } from "../DeepSeaPressureScene";
import { KikoToken } from "../KikoToken";
import { PageHeading } from "../PageHeading";
import { TactileButton } from "../TactileButton";
import "./HomePage.css";

/** The active mission as the centre of the page: question, why it matters, one action, a preview of the stage. */
function ActiveMission({ done, resume }: { done: boolean; resume: boolean }) {
  const preview = deriveMission("misconception_present", "idle").scene;
  return (
    <EditorialFrame label="Aktif görev" labelledBy="active-mission-title" testId="active-mission" glow>
      <div className="mission-frame">
        <div className="mission-frame__text">
          <h2 id="active-mission-title">{done ? "Görevi tamamladın" : "İki tank, bir tahmin"}</h2>
          <p>
            {done
              ? "Derin Deniz görevini tamamladın. Kanıtın öğretmenine gitti."
              : "Derin Deniz Üssü'nde iki su tankı var: biri geniş, biri dar; ikisinde de su 5 metre yüksekliğinde. Kiko'nun bir tahmini var ama emin değil. Ne düşündüğünü ve nedenini ona anlat."}
          </p>
          <p className="mission-frame__meta">
            {done ? <Tag tone="success" icon="check">Tamamlandı</Tag> : <Tag icon="bolt">Bağımsız görev</Tag>}{" "}
            <Tag icon="clock">≈ 5 dk</Tag>
          </p>
          <TactileButton
            href={`#${done ? planetPath("baros") : ROUTES.mission}`}
            icon={done ? "planet" : "play"}
          >
            {done ? "Gezegenime git" : resume ? "Kaldığın yerden devam et" : "Göreve başla"}
          </TactileButton>
        </div>
        <div className="mission-frame__scene" aria-hidden="true">
          <DeepSeaPressureScene stage="misconception_present" scene={preview} fill={SAME_WATER} />
        </div>
      </div>
    </EditorialFrame>
  );
}

/** Independent, assisted and Kiko's energy on one 0..100 line. */
function Evidence({ twin }: { twin: StudentTwin }) {
  const topic = masteryOf(twin);
  return (
    <SectionCard
      id="evidence-title"
      title="Kanıt ve ilerleme"
      description="Tek başına puanın, görevi kimsenin yardımı olmadan yaptığında artar."
      action={<TactileButton href={`#${ROUTES.collection}`} variant="secondary" icon="trophy">Koleksiyonumu aç</TactileButton>}
    >
      <EvidenceRail
        title="Keşif puanların · 0-100"
        values={[
          { kind: "independent", label: "Tek başına keşif puanın", value: topic.independent_score, testId: "bar-independent" },
          { kind: "assisted", label: "Destekle keşif puanın", value: topic.assisted_score, testId: "bar-assisted" },
          { kind: "energy", label: "Kiko'nun enerjisi", value: twin.kiko_state.energy_level, testId: "bar-energy" },
        ]}
      />
    </SectionCard>
  );
}

/** Baros as a route: the three zones on one spine. */
function BarosRoute({ twin }: { twin: StudentTwin }) {
  const zones = deriveZones(twin);
  const firstOpen = zones.findIndex((z) => z.status !== "mastered");
  const all = firstOpen === -1;
  return (
    <SectionCard
      id="route-title"
      title="Baros rotası"
      description="Üç bölgeyi sırayla aç: şu an Derin Deniz Üssü'ndesin."
      testId="baros-route"
      action={<TactileButton href={`#${ROUTES.universe}`} variant="secondary" icon="planet">Evrene git</TactileButton>}
    >
      <ProgressSpine
        steps={zones.map((z) => ({ id: z.id, label: z.name }))}
        currentIndex={all ? zones.length - 1 : firstOpen}
        allDone={all}
        label="Baros rotası"
      />
    </SectionCard>
  );
}

const UPCOMING = [
  { name: "Günlük seri", rule: "Her gün göreve katıl, serini büyüt." },
  { name: "Kiko kostümleri", rule: "Rozet topladıkça yeni aksesuarlar açılır." },
  ...PREVIEW_BADGES.map((b) => ({ name: b.title, rule: b.description })),
];

/** Features that are designed but not open yet: one note says so, the list stays quiet. */
function Upcoming() {
  return (
    <SectionCard
      id="soon-title"
      title="Yaklaşan keşifler"
      description="Önizleme: bu özellikler henüz açık değil."
      testId="upcoming"
      className="dash-grid--wide"
    >
      <ol className="timeline">
        {UPCOMING.map((u) => (
          <li key={u.name} className="timeline__item">
            <span className="timeline__name">{u.name}</span>
            <span className="timeline__rule">{u.rule}</span>
          </li>
        ))}
      </ol>
    </SectionCard>
  );
}

/** A warm, secondary note: it supports the mission and never competes with it. */
function KikoNote() {
  return (
    <SectionCard id="kiko-note" title="Kiko'nun notu" tone="accent" testId="kiko-note">
      <div className="kiko-note">
        <KikoToken size={44} />
        <p>Cevabı sana söylemem. Sorular sorarım, sen düşünürsün. Takılırsan birlikte bakarız.</p>
      </div>
    </SectionCard>
  );
}

export function HomePage({ twin, resume = false }: { twin: StudentTwin; /** A conversation is in progress: the mission link says so. */ resume?: boolean }) {
  const done = masteryOf(twin).status === "mastered";
  return (
    <LearningCanvas>
      <PageHeading
        id="home-title"
        eyebrow="Keşif Atlası · Bugün"
        title={`Merhaba ${twin.name}!`}
        subtitle="Bugünkü öğrenme rotan hazır."
      />
      <ActiveMission done={done} resume={resume} />
      <div className="dash-grid">
        <Evidence twin={twin} />
        <div className="dash-stack">
          <BarosRoute twin={twin} />
          <KikoNote />
        </div>
        <Upcoming />
      </div>
    </LearningCanvas>
  );
}
