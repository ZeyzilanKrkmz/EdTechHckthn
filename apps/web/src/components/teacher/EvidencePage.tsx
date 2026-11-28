import type { TeacherDashboardResponse } from "../../api/types";
import { label } from "../../features/content/labels";
import { TOPIC_LABEL } from "../../features/teacher/evidence";
import { Card, PageHeader, StatusMessage } from "../../ui";
import { AiNotice } from "./AiNotice";
import { EvidenceCard } from "./EvidenceCard";
import "./TeacherPages.css";

export function EvidencePage({ data }: { data: TeacherDashboardResponse }) {
  return (
    <div className="stack">
      <PageHeader
        id="evidence-title"
        eyebrow="İnsan onaylı süreç"
        title="Öğrenme Kanıtları"
        subtitle="Öğrencinin kendi sözleri ile yapay zekânın çıkarımı yan yana. Karar sizin."
      />
      <AiNotice />
      {data.students.map((s) => (
        <Card key={s.student_id} labelledBy={`ev-${s.student_id}`}>
          <h2 id={`ev-${s.student_id}`}>
            {s.name} · {label(TOPIC_LABEL, s.topic)}
          </h2>
          {s.evidences.length === 0 ? (
            <StatusMessage kind="empty" testId="evidence-empty">
              Henüz kanıt yok. Öğrenci simülasyonu tamamlayınca kanıt burada görünür.
            </StatusMessage>
          ) : (
            <ul className="list-reset stack">
              {s.evidences.map((e) => (
                <EvidenceCard key={e.evidence_id} evidence={e} />
              ))}
            </ul>
          )}
        </Card>
      ))}
    </div>
  );
}
