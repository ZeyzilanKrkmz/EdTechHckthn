import type { TeacherDashboardResponse } from "../../api/types";
import { label } from "../../features/content/labels";
import { TOPIC_LABEL } from "../../features/teacher/evidence";
import { FOCUS_TOPIC } from "../../features/twin/mastery";
import { Button, EmptyState, PageHeader } from "../../ui";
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
        <section className="teacher-section" key={s.student_id} aria-labelledby={`ev-${s.student_id}`}>
          <h2 id={`ev-${s.student_id}`}>
            {s.name} · {label(TOPIC_LABEL, FOCUS_TOPIC)}
          </h2>
          {s.evidences.length === 0 ? (
            <EmptyState
              icon="doc"
              title="Henüz öğrenme kanıtı oluşmadı"
              description="Ece bağımsız Derin Deniz simülasyonunu tamamlamadığı için karşılaştırılacak bir öğrenci sözü veya sistem çıkarımı yok. Görev tamamlandığında kanıt otomatik olarak burada görünür."
              testId="evidence-empty"
              action={
                <Button href="#/ogrenci/gorevlerim" variant="ghost" icon="play">
                  Demo görevini görüntüle
                </Button>
              }
            />
          ) : (
            <ul className="list-reset stack">
              {s.evidences.map((e) => (
                <EvidenceCard key={e.evidence_id} evidence={e} />
              ))}
            </ul>
          )}
        </section>
      ))}
    </div>
  );
}
