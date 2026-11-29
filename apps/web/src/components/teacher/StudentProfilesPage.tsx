import type { StudentTwin } from "../../api/types";
import { STATUS_LABEL, TOPIC_LABEL } from "../../features/teacher/evidence";
import { initialsOf } from "../../features/twin/level";
import { label } from "../../features/content/labels";
import { PageHeader, StatusMessage } from "../../ui";
import "./TeacherPages.css";

/**
 * Read-only student card. Contract v2 has no teacher-entered learning profile: every value here is
 * measured by the student's own tasks, so nothing on this page can be typed in.
 */
export function StudentProfilesPage({ twin }: { twin: StudentTwin | undefined }) {
  return (
    <div className="stack">
      <PageHeader
        id="profiles-title"
        eyebrow="Öğrenci verileri"
        title="Öğrenci Profilleri"
        subtitle="Skorlar ve yanılgılar öğrencinin kendi görevlerinden gelir, elle girilmez."
      />
      {!twin ? (
        <StatusMessage kind="empty">Öğrenci verisi henüz yok.</StatusMessage>
      ) : (
        <section className="teacher-section" aria-labelledby="current-profile">
          <div className="profile-summary">
            <span className="profile-summary__avatar" aria-hidden="true">
              {initialsOf(twin.name)}
            </span>
            <h2 id="current-profile">{twin.name} · mevcut profil</h2>
          </div>
          <dl className="facts">
            <div>
              <dt>Sınıf</dt>
              <dd>{twin.grade}. sınıf</dd>
            </div>
            {Object.entries(twin.topic_mastery).map(([topic, m]) => (
              <div key={topic}>
                <dt>{label(TOPIC_LABEL, topic)}</dt>
                <dd>
                  {label(STATUS_LABEL, m.status)} · bağımsız {m.independent_score}/100, destekli {m.assisted_score}/100
                  {m.active_misconceptions.length > 0 && ` · aktif yanılgı: ${m.active_misconceptions.length}`}
                </dd>
              </div>
            ))}
          </dl>
        </section>
      )}
    </div>
  );
}
