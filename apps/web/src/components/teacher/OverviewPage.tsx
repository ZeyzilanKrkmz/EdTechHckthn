import type { TeacherDashboardResponse, TeacherStudentCard } from "../../api/types";
import { label } from "../../features/content/labels";
import { STATUS_LABEL, TOPIC_LABEL } from "../../features/teacher/evidence";
import { FOCUS_TOPIC, masteryOf } from "../../features/twin/mastery";
import { Button, MetricStrip, PageHeader, ProgressBar, Tag } from "../../ui";
import { AiNotice } from "./AiNotice";
import "./TeacherPages.css";

function StudentRow({ student }: { student: TeacherStudentCard }) {
  const headingId = `ov-${student.student_id}`;
  const mastery = masteryOf(student);
  return (
    <section className="teacher-insight fx-soft fx-border fx-edge" aria-labelledby={headingId}>
      <div className="teacher-insight__head">
        <div>
          <p className="teacher-insight__eyebrow">Öncelikli içgörü</p>
        <h2 id={headingId}>
          {student.name} · {label(TOPIC_LABEL, FOCUS_TOPIC)}
        </h2>
        </div>
        <div className="teacher-insight__action">
          <Tag tone={mastery.status === "mastered" ? "success" : "warning"} icon={mastery.status === "mastered" ? "check" : "warning"}>
            {label(STATUS_LABEL, mastery.status)}
          </Tag>
          <Button href="#/ogretmen/kanitlar" icon="doc">
            Kanıtları incele
          </Button>
        </div>
      </div>
      <div className="score-compare" aria-label="Bağımsız ve yardımlı skor karşılaştırması">
        <div>
          <ProgressBar
          testId="score-independent"
          label="Bağımsız skor"
          value={mastery.independent_score}
          tone="brand"
        />
          <p>Öğrencinin tek başına yaptığı performans</p>
        </div>
        <div>
          <ProgressBar
          testId="score-assisted"
          label="Destekli skor"
          value={mastery.assisted_score}
          tone="accent"
        />
          <p>Destekle yapılan performans, bağımsız becerinin yerine geçmez.</p>
        </div>
      </div>
    </section>
  );
}

export function OverviewPage({ data }: { data: TeacherDashboardResponse }) {
  const evidences = data.students.flatMap((s) => s.evidences);
  // there is no decision endpoint yet: every evidence waits for the teacher
  const waiting = evidences.length;
  return (
    <div className="stack">
      <PageHeader
        id="overview-title"
        eyebrow="Sınıf durumu"
        title="Genel Bakış"
        subtitle="Öğrencilerinizin bağımsız ve yardımlı performansını bir arada görün."
      />
      <AiNotice />
      <MetricStrip
        label="Sınıf özeti"
        items={[
          { label: "Öğrenci", value: data.students.length },
          { label: "Öğrenme kanıtı", value: evidences.length },
          { label: "İnceleme bekleyen", value: waiting },
        ]}
      />
      {data.students.map((s) => (
        <StudentRow key={s.student_id} student={s} />
      ))}
    </div>
  );
}
