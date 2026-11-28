import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../api/client";
import type { TeacherStudentSummary } from "../../api/types";
import { label } from "../../features/content/labels";
import { STATUS_LABEL, TOPIC_LABEL, useTeacherDashboard } from "../../features/teacher/evidence";
import { EvidenceCard } from "./EvidenceCard";
import "./TeacherView.css";

function StudentBlock({ student }: { student: TeacherStudentSummary }) {
  const headingId = `student-${student.student_id}`;
  return (
    <section className="card teacher-student" aria-labelledby={headingId}>
      <h3 id={headingId}>
        {student.name} · {label(TOPIC_LABEL, student.topic)}
      </h3>
      <p className="teacher-student__status">Durum: {label(STATUS_LABEL, student.status)}</p>

      <div className="scores">
        <div className="score" data-testid="score-independent">
          <span className="score__label">Bağımsız skor</span>
          <strong className="score__value">{student.independent_score}</strong>
          <span className="score__note">Öğrencinin tek başına yaptığı performans</span>
        </div>
        <div className="score" data-testid="score-assisted">
          <span className="score__label">Yardımlı skor</span>
          <strong className="score__value">{student.assisted_score}</strong>
          <span className="score__note">Destekle yapılan performans; bağımsız becerinin yerine geçmez</span>
        </div>
      </div>

      <h4>Öğrenme kanıtları</h4>
      {student.evidences.length === 0 ? (
        <p className="status" data-testid="evidence-empty">
          Henüz kanıt yok. Öğrenci simülasyonu tamamlayınca kanıt burada görünür.
        </p>
      ) : (
        <ul className="evidence-list">
          {student.evidences.map((e) => (
            <EvidenceCard key={e.evidence_id} evidence={e} />
          ))}
        </ul>
      )}
    </section>
  );
}

export function TeacherView() {
  const { data, isPending, isError, refetch, isFetching } = useTeacherDashboard();
  const queryClient = useQueryClient();
  const reset = useMutation({
    mutationFn: () => api.resetDemo(),
    onSuccess: () => queryClient.invalidateQueries(),
  });

  return (
    <div className="stack">
      <section className="card" aria-labelledby="teacher-title">
        <h2 id="teacher-title">Öğretmen paneli</h2>
        <p className="notice" data-testid="ai-notice">
          Bu panelde yapay zekâ çıkarımları yalnızca öneridir, kesin karar değildir. Son karar
          öğretmene aittir. Tek bir kanıt yeterlilik anlamına gelmez.
        </p>
        <div className="teacher-demo">
          <button className="btn" onClick={() => reset.mutate()} disabled={reset.isPending}>
            {reset.isPending ? "Sıfırlanıyor..." : "Demoyu sıfırla"}
          </button>
          {reset.isError && (
            <span className="status status--error" role="alert">
              Sıfırlanamadı, tekrar dene.
            </span>
          )}
        </div>
      </section>

      {isPending && <p className="status" role="status">Panel yükleniyor...</p>}

      {isError && (
        <div className="status status--error" role="alert">
          <p>Panel verisi alınamadı.</p>
          <button className="btn" onClick={() => refetch()} disabled={isFetching}>
            Tekrar dene
          </button>
        </div>
      )}

      {data && data.students.length === 0 && <p className="status">Henüz öğrenci verisi yok.</p>}

      {data?.students.map((s) => <StudentBlock key={s.student_id} student={s} />)}
    </div>
  );
}
