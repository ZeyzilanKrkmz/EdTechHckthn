import type { TeacherDashboardResponse, TeacherStudentSummary } from "../../api/types";
import { label } from "../../features/content/labels";
import { STATUS_LABEL, TOPIC_LABEL, evidenceState } from "../../features/teacher/evidence";
import { Button, Card, PageHeader, Stat, Tag } from "../../ui";
import { AiNotice } from "./AiNotice";
import "./TeacherPages.css";

function StudentRow({ student }: { student: TeacherStudentSummary }) {
  const headingId = `ov-${student.student_id}`;
  return (
    <Card labelledBy={headingId}>
      <div className="row-head">
        <h2 id={headingId}>
          {student.name} · {label(TOPIC_LABEL, student.topic)}
        </h2>
        <Tag tone={student.status === "mastered" ? "success" : "warning"} icon={student.status === "mastered" ? "check" : "warning"}>
          {label(STATUS_LABEL, student.status)}
        </Tag>
      </div>
      <div className="grid">
        <Stat
          testId="score-independent"
          label="Bağımsız skor"
          value={student.independent_score}
          note="Öğrencinin tek başına yaptığı performans"
        />
        <Stat
          testId="score-assisted"
          label="Yardımlı skor"
          value={student.assisted_score}
          note="Destekle yapılan performans; bağımsız becerinin yerine geçmez"
        />
      </div>
      <p className="row-actions">
        <Button href="#/ogretmen/kanitlar" icon="doc">
          Kanıtları incele
        </Button>
      </p>
    </Card>
  );
}

export function OverviewPage({ data }: { data: TeacherDashboardResponse }) {
  const evidences = data.students.flatMap((s) => s.evidences);
  const waiting = evidences.filter((e) => evidenceState(e) === "needs_review").length;
  return (
    <div className="stack">
      <PageHeader
        id="overview-title"
        eyebrow="Sınıf durumu"
        title="Genel Bakış"
        subtitle="Öğrencilerinizin bağımsız ve yardımlı performansını bir arada görün."
      />
      <AiNotice />
      <div className="grid" aria-label="Özet">
        <Stat label="Öğrenci" value={data.students.length} />
        <Stat label="Öğrenme kanıtı" value={evidences.length} />
        <Stat label="İncelemenizi bekleyen" value={waiting} />
      </div>
      {data.students.map((s) => (
        <StudentRow key={s.student_id} student={s} />
      ))}
    </div>
  );
}
