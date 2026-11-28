import type { LearningEvidence } from "../../api/types";
import {
  MISCONCEPTION_LABEL,
  SCENARIO_LABEL,
  TEACHER_FLAG_LABEL,
  evidenceState,
} from "../../features/teacher/evidence";
import { label } from "../../features/content/labels";

export function EvidenceCard({ evidence }: { evidence: LearningEvidence }) {
  const state = evidenceState(evidence);
  const needsReview = state === "needs_review";

  return (
    <li
      className={`evidence evidence--${state}`}
      data-testid={`evidence-${evidence.evidence_id}`}
      data-state={state}
    >
      <header className="evidence__head">
        <h4>{label(SCENARIO_LABEL, evidence.scenario_id)}</h4>
        <span className={`tag ${needsReview ? "tag--assisted" : "tag--independent"}`}>
          {needsReview ? "⚠ İnceleme gerekli" : "✔ AI önerisi: yanılgı çözülmüş görünüyor"}
        </span>
        <span className="tag">
          {evidence.performance_type === "independent" ? "Bağımsız görev" : "Destekli görev"}
        </span>
      </header>

      <div className="evidence__compare">
        <figure className="evidence__quote">
          <figcaption>Öğrencinin sözü</figcaption>
          <blockquote>“{evidence.student_quote}”</blockquote>
        </figure>
        <div className="evidence__ai">
          <h5>Yapay zekâ çıkarımı (öneri)</h5>
          <p>{evidence.ai_reasoning}</p>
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
