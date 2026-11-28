import { motion } from "motion/react";
import type { KikoChatApi } from "../../features/chat/useKikoChat";
import { MISSION_STEPS, stepIndexOf } from "../../features/chat/missionSteps";
import { AchievementBadge, Button, Card, CountUp, PageHeader, Stepper, Tag } from "../../ui";
import { KikoChat } from "./KikoChat";
import { KikoSpeech } from "./KikoSpeech";
import "./MissionPage.css";

function MissionBrief({ chat }: { chat: KikoChatApi }) {
  const independent = chat.performance === "independent";
  return (
    <Card tone="brand" labelledBy="brief-title">
      <div className="brief__head">
        <h2 id="brief-title" className="brief__title">
          Görev özeti
        </h2>
        <p className="brief__tags">
          <Tag tone={independent ? "brand" : "warning"} icon={independent ? "bolt" : "star"} testId="task-label">
            {independent ? "Bağımsız görev" : "Destekli görev"}
          </Tag>
          <Tag icon="clock">≈ 5 dk</Tag>
          <Tag icon="tasks">{MISSION_STEPS.length} küçük adım</Tag>
        </p>
      </div>
      <KikoSpeech>
        <p>
          Derin Deniz Üssü'nde alarm var! Baraj duvarı en altta neden daha kalın yapılır? Cevabı sana
          vermeyeceğim, birlikte düşüneceğiz. Hazır mısın kaşif?
        </p>
      </KikoSpeech>
    </Card>
  );
}

const CONFETTI = ["#ffc83d", "#6a49c0", "#17734d", "#a8261f", "#1d5fa8", "#ffc83d", "#6a49c0", "#17734d"];

function MissionComplete({ chat }: { chat: KikoChatApi }) {
  const change = chat.scoreChange;
  return (
    <Card tone="success" labelledBy="complete-title" className="complete" testId="mission-complete">
      <span className="complete__confetti" aria-hidden="true">
        {CONFETTI.map((color, i) => (
          <motion.span
            key={i}
            className="complete__piece"
            style={{ background: color, left: `${8 + i * 12}%` }}
            initial={{ y: -10, opacity: 1 }}
            animate={{ y: 60, opacity: 0, rotate: 90 + i * 40 }}
            transition={{ duration: 1.4, delay: i * 0.06 }}
          />
        ))}
      </span>
      <h2 id="complete-title">Görev tamamlandı!</h2>
      <p>Harika! Kanıtın öğretmenine gönderildi, skorun güncellendi. Öğretmenin inceleyecek.</p>
      {change && (
        <p className="complete__score" data-testid="score-change">
          Bağımsız keşif puanın: <CountUp from={change.before} to={change.after} />/100
          <span className="sr-only">
            {" "}
            ({change.before} puandan {change.after} puana yükseldi)
          </span>
        </p>
      )}
      <ul className="complete__badges" aria-label="Yeni rozet">
        <AchievementBadge
          title="Derin Deniz Kaşifi"
          description="Barajın neden altta kalın olduğunu kendi başına açıkladın."
          icon="trophy"
          state="earned"
          testId="new-badge"
        />
      </ul>
      <div className="complete__actions">
        <Button href="#/ogrenci/gezegenim" icon="planet">
          Gezegenime git
        </Button>
        <Button href="#/ogrenci/rozetlerim" variant="ghost" icon="trophy">
          Rozetlerimi gör
        </Button>
      </div>
    </Card>
  );
}

export function MissionPage({ chat }: { chat: KikoChatApi }) {
  const completed = chat.evaluation.isSuccess;
  return (
    <div className="stack">
      <PageHeader
        id="mission-title"
        eyebrow="Görev 1 · Derin Deniz Üssü"
        title="Derin Deniz Görevi"
        subtitle="Düşün, dene, açıkla. Kiko sana sorular soracak."
      />
      <MissionBrief chat={chat} />
      <Stepper
        steps={MISSION_STEPS}
        currentIndex={stepIndexOf(chat.state)}
        allDone={completed}
        label="Keşif yolu"
      />
      <KikoChat chat={chat} />
      {completed && <MissionComplete chat={chat} />}
    </div>
  );
}
