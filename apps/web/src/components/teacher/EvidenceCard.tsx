import type { LearningEvidence } from "../../api/types";
import { label } from "../../features/content/labels";
import {
  MISCONCEPTION_LABEL,
  SCENARIO_LABEL,
  TEACHER_FLAG_LABEL,
  evidenceState,
  splitReasoning,
} from "../../features/teacher/evidence";
import { Icon, Tag } from "../../ui";
import "./EvidenceCard.css";

export function EvidenceCard({ evidence }: { evidence: LearningEvidence }) {
  const state = evidenceState(evidence);
  const assisted = evidence.performance_type !== "independent";
  const { reasoning, nextStep } = splitReasoning(evidence.ai_reasoning);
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
        <Tag tone="warning" icon="clock">
          İncelemenizi bekliyor
        </Tag>
        <Tag icon="bolt">{assisted ? "Destekli (ipucuyla)" : "Bağımsız görev"}</Tag>
      </header>

      <div className="evidence__compare">
        <figure className="evidence__quote">
          <figcaption>Öğrencinin sözü</figcaption>
          <blockquote>“{evidence.student_quote}”</blockquote>
        </figure>
        <div className="evidence__ai">
          <h4>
            <Icon name="bolt" /> <span>AI'ın önerisi</span> <Tag tone="info">Karar değil</Tag>
          </h4>
          <p>{reasoning}</p>
        </div>
        <div className="evidence__decision">
          <h4>
            <Icon name="user" /> Öğretmen kararı
          </h4>
          <p>İnceleyin; karar düğmeleri yakında.</p>
          <p className="evidence__system" data-testid="evidence-system">
            <strong>Sistemin yaptığı (otomatik):</strong>{" "}
            {assisted
              ? "Destekle keşif puanı güncellendi; bağımsız skor değişmedi."
              : `Bağımsız skor +${evidence.confidence_delta} güncellendi${
                  evidence.misconception_resolved
                    ? `; "${label(MISCONCEPTION_LABEL, evidence.resolved_tag)}" yanılgı etiketi kaldırıldı.`
                    : "."
                }`}
          </p>
          <p className="evidence__soon">Kanıtı onaylama ve ek kanıt isteme yakında.</p>
        </div>
      </div>

      {nextStep && (
        <div className="evidence__next" data-testid="evidence-next">
          <h4>
            <Icon name="arrow" /> Sonraki adım
          </h4>
          <p>{nextStep}</p>
        </div>
      )}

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
