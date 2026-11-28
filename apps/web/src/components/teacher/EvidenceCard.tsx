import type { LearningEvidence } from "../../api/types";
import { label } from "../../features/content/labels";
import {
  MISCONCEPTION_LABEL,
  SCENARIO_LABEL,
  TEACHER_FLAG_LABEL,
  evidenceState,
} from "../../features/teacher/evidence";
import { Button, Icon, Tag } from "../../ui";
import "./EvidenceCard.css";

/** Vision: the teacher's own decision. Disabled on purpose until a decision endpoint exists. */
function ReviewActions() {
  return (
    <div className="evidence__review" role="group" aria-label="Öğretmen kararı (önizleme)">
      <Tag tone="warning" icon="clock">
        Önizleme · yakında
      </Tag>
      <Button variant="secondary" icon="check" disabled>
        Kanıtı onayla
      </Button>
      <Button variant="ghost" icon="refresh" disabled>
        Daha fazla kanıt iste
      </Button>
    </div>
  );
}

export function EvidenceCard({ evidence }: { evidence: LearningEvidence }) {
  const state = evidenceState(evidence);
  const needsReview = state === "needs_review";
  const titleId = `evidence-title-${evidence.evidence_id}`;

  return (
    <li
      className={`evidence evidence--${state} fx-soft`}
      data-testid={`evidence-${evidence.evidence_id}`}
      data-state={state}
      aria-labelledby={titleId}
    >
      <header className="evidence__head">
        <h3 id={titleId}>{label(SCENARIO_LABEL, evidence.scenario_id)}</h3>
        <Tag tone={needsReview ? "warning" : "success"} icon={needsReview ? "warning" : "check"}>
          {needsReview ? "İnceleme gerekli" : "AI önerisi: yanılgı çözülmüş görünüyor"}
        </Tag>
        <Tag icon="bolt">
          {evidence.performance_type === "independent" ? "Bağımsız görev" : "Destekli görev"}
        </Tag>
      </header>

      <div className="evidence__compare">
        <figure className="evidence__quote">
          <figcaption>Öğrencinin sözü</figcaption>
          <blockquote>“{evidence.student_quote}”</blockquote>
        </figure>
        <div className="evidence__ai">
          <h4>
            <Icon name="bolt" /> <span>Yapay zekâ çıkarımı (öneri)</span> <Tag tone="info">Karar değil</Tag>
          </h4>
          <p>{evidence.ai_reasoning}</p>
        </div>
        <div className="evidence__decision">
          <h4>
            <Icon name="user" /> Öğretmen kararı
          </h4>
          <p>Karar henüz verilmedi. Onay veya ek kanıt talebi yalnızca sizin elinizde.</p>
          <ReviewActions />
        </div>
      </div>

      <dl className="evidence__facts">
        <div>
          <dt>İlgili yanılgı</dt>
          <dd>{label(MISCONCEPTION_LABEL, evidence.resolved_tag)}</dd>
        </div>
        <div>
          <dt>Önerilen güven artışı</dt>
          <dd>+{evidence.confidence_delta}</dd>
        </div>
        <div>
          <dt>Yönlendirme önerisi</dt>
          <dd>{label(TEACHER_FLAG_LABEL, evidence.teacher_flag)}</dd>
        </div>
      </dl>

    </li>
  );
}
