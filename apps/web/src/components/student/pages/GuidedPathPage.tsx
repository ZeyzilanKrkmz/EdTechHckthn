import { useState, type FormEvent } from "react";
import type { Recommendation, StudentTwin } from "../../../api/types";
import { STUDENT_FORMAT_LABEL, label } from "../../../features/content/labels";
import { studentRecommendations } from "../../../features/content/policy";
import { planetPath } from "../../../features/navigation/studentRoutes";
import {
  GUIDE_STEPS,
  MIN_IDEA_CHARS,
  isIdeaValid,
  pickGuidedContent,
  type GuideScript,
} from "../../../features/universe/guide";
import { setGuideSteps, useGuideProgress } from "../../../features/universe/guideProgress";
import { Card, StatusMessage, Stepper, Tag } from "../../../ui";
import { PageHeading } from "../PageHeading";
import type { RecommendationsState } from "../studentTypes";
import { TactileButton } from "../TactileButton";
import { KikoSpeech } from "../KikoSpeech";
import "./GuidedPathPage.css";

interface StepProps {
  rec: Recommendation;
  script: GuideScript;
  onDone: () => void;
}

function LookStep({ rec, script, onDone }: StepProps) {
  const { content } = rec;
  return (
    <Card labelledBy="step-title" testId="guide-step-look">
      <h2 id="step-title">1. Bak ve incele</h2>
      <KikoSpeech>
        <p>{script.lookPrompt}</p>
      </KikoSpeech>
      <p className="guide__meta">
        <Tag tone="warning" icon="star">
          Destekli görev
        </Tag>
        <Tag icon="clock">{content.duration_min} dk</Tag>
        <Tag icon="play">{label(STUDENT_FORMAT_LABEL, content.format)}</Tag>
      </p>
      <div className="guide__actions">
        <TactileButton href={content.url} variant="secondary" icon="arrow">
          İçeriği aç: {content.title}
        </TactileButton>
        <TactileButton icon="check" onClick={onDone}>
          İncelemeyi bitirdim
        </TactileButton>
      </div>
    </Card>
  );
}

function IdeaStep({ script, onDone }: Pick<StepProps, "script" | "onDone">) {
  const [text, setText] = useState("");
  const valid = isIdeaValid(text);
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (valid) onDone();
  };
  return (
    <Card labelledBy="step-title" testId="guide-step-idea">
      <h2 id="step-title">2. Bir fikir yaz</h2>
      <KikoSpeech>
        <p>{script.ideaPrompt}</p>
      </KikoSpeech>
      <form className="guide__form" onSubmit={submit}>
        <label htmlFor="guide-idea" className="guide__label">
          Kendi cümlenle yaz
        </label>
        <textarea
          id="guide-idea"
          className="ui-input"
          rows={3}
          maxLength={400}
          value={text}
          onChange={(e) => setText(e.target.value)}
          aria-describedby="guide-idea-hint"
        />
        <p id="guide-idea-hint" className="guide__hint">
          En az {MIN_IDEA_CHARS} karakter yaz. Doğru ya da yanlış yok, düşünmen yeter.
        </p>
        <TactileButton type="submit" icon="check" disabled={!valid}>
          Fikrimi kaydet
        </TactileButton>
      </form>
    </Card>
  );
}

function CheckStep({ script, onDone }: Pick<StepProps, "script" | "onDone">) {
  const [choice, setChoice] = useState<string | null>(null);
  const [wrong, setWrong] = useState(false);
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (choice === null) return;
    if (choice === script.correctId) onDone();
    else setWrong(true);
  };
  return (
    <Card labelledBy="step-title" testId="guide-step-check">
      <h2 id="step-title">3. Mini soru</h2>
      <form className="guide__form" onSubmit={submit}>
        <fieldset className="guide__options">
          <legend>{script.question}</legend>
          {script.options.map((o) => (
            <label key={o.id} className="guide__option">
              <input
                type="radio"
                name="guide-check"
                value={o.id}
                checked={choice === o.id}
                onChange={() => {
                  setChoice(o.id);
                  setWrong(false);
                }}
              />
              <span>{o.text}</span>
            </label>
          ))}
        </fieldset>
        {wrong && (
          <div data-testid="guide-hint">
            <StatusMessage kind="info">
              <p>Henüz değil, ama çok yakınsın. Kiko'nun ipucu: {script.hint}</p>
            </StatusMessage>
          </div>
        )}
        <TactileButton type="submit" icon="check" disabled={choice === null}>
          Cevabı kontrol et
        </TactileButton>
      </form>
    </Card>
  );
}

function KeyEarned({ planetId }: { planetId: string }) {
  return (
    <Card tone="success" labelledBy="earned-title" testId="guide-complete">
      <h2 id="earned-title">Rehber anahtarını kazandın!</h2>
      <p>
        Kapı açıldı ve gümüş mührü aldın. Kendi başına çözdüğünde altın mühür de kazanabilirsin.
        Bağımsız puanın yalnızca kendi başına çözdüğünde artar.
      </p>
      <TactileButton href={`#${planetPath(planetId)}`} icon="planet">
        Gezegene dön
      </TactileButton>
    </Card>
  );
}

export function GuidedPathPage({
  twin,
  planetId,
  recs,
}: {
  twin: StudentTwin;
  planetId: string;
  recs: RecommendationsState;
}) {
  const progress = useGuideProgress();

  let body;
  if (recs.isPending) {
    body = <StatusMessage kind="loading">Kiko sana uygun içeriği seçiyor...</StatusMessage>;
  } else if (recs.isError) {
    body = (
      <StatusMessage kind="error" onRetry={recs.refetch} retryDisabled={recs.isFetching}>
        İçerik şu an alınamadı. Kapıyı simülasyonla da açabilirsin.
      </StatusMessage>
    );
  } else {
    const visible = studentRecommendations(recs.recommendations, twin.learning_profile.attention_span_min);
    const picked = pickGuidedContent(visible);
    if (!picked) {
      body = (
        <StatusMessage kind="empty">
          Şu an rehberli bir içerik yok. Kapıyı simülasyonla açabilirsin.
        </StatusMessage>
      );
    } else {
      const { rec, script } = picked;
      const done = progress[rec.content.content_id] ?? 0;
      const advance = () => setGuideSteps(rec.content.content_id, done + 1);
      body = (
        <>
          <Stepper
            steps={GUIDE_STEPS}
            currentIndex={Math.min(done, GUIDE_STEPS.length - 1)}
            allDone={done >= GUIDE_STEPS.length}
            label="Rehberli yol"
          />
          {done === 0 && <LookStep rec={rec} script={script} onDone={advance} />}
          {done === 1 && <IdeaStep script={script} onDone={advance} />}
          {done === 2 && <CheckStep script={script} onDone={advance} />}
          {done >= GUIDE_STEPS.length && <KeyEarned planetId={planetId} />}
        </>
      );
    }
  }

  return (
    <div className="stack">
      <PageHeading
        id="guide-title"
        eyebrow="Rehber anahtarı · Baros"
        title="Kiko ile rehberli yol"
        subtitle="Üç küçük adımda sana uygun içeriği tamamla ve kapının anahtarını kazan."
      />
      {body}
    </div>
  );
}
