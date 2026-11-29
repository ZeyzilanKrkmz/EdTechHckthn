import type { TeacherDashboardResponse, TeacherStudentCard } from "../../api/types";
import { label } from "../../features/content/labels";
import { STATUS_LABEL, TOPIC_LABEL } from "../../features/teacher/evidence";
import { DEMO_STUDENT_ID } from "../../features/twin/useTwin";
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

/** Everyone except the demo student: one compact row each, so a class of 24 stays readable. */
function ClassRoster({ students }: { students: readonly TeacherStudentCard[] }) {
  if (students.length === 0) return null;
  return (
    <section className="teacher-section" aria-labelledby="roster-title" data-testid="class-roster">
      <h2 id="roster-title">Sınıfın diğer öğrencileri</h2>
      <ul className="roster">
        {students.map((s) => {
          const m = masteryOf(s);
          return (
            <li key={s.student_id} className="roster__row" data-testid={`roster-${s.student_id}`}>
              <strong>{s.name}</strong>
              <Tag tone={m.status === "mastered" ? "success" : "neutral"}>{label(STATUS_LABEL, m.status)}</Tag>
              <span>
                Bağımsız {m.independent_score}/100 · destekli {m.assisted_score}/100
              </span>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

export function OverviewPage({ data }: { data: TeacherDashboardResponse }) {
  const evidences = data.students.flatMap((s) => s.evidences);
  // the demo student keeps the full card; if she is not in the class, the first student takes her place
  const featured = data.students.find((s) => s.student_id === DEMO_STUDENT_ID) ?? data.students[0];
  const others = data.students.filter((s) => s !== featured);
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
        ]}
      />
      {featured && <StudentRow student={featured} />}
      <ClassRoster students={others} />
    </div>
  );
}
