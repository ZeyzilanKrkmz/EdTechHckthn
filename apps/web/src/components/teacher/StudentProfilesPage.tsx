import type { StudentTwin } from "../../api/types";
import { STATUS_LABEL, TOPIC_LABEL } from "../../features/teacher/evidence";
import { initialsOf } from "../../features/twin/level";
import { label } from "../../features/content/labels";
import { FactList, PageHeader, ProfileSummary, SectionCard, StatusMessage } from "../../ui";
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
        title="Öğrenci Profilleri"
        subtitle="Skorlar ve yanılgılar öğrencinin kendi görevlerinden gelir, elle girilmez."
      />
      {!twin ? (
        <StatusMessage kind="empty">Öğrenci verisi henüz yok.</StatusMessage>
      ) : (
        <SectionCard id="current-profile" title={`${twin.name} · mevcut profil`}>
          <div className="stack">
            <ProfileSummary initials={initialsOf(twin.name)} name={twin.name} detail={`${twin.grade}. sınıf`} />
            <FactList
              facts={[
                { label: "Sınıf", value: `${twin.grade}. sınıf` },
                ...Object.entries(twin.topic_mastery).map(([topic, m]) => ({
                  label: label(TOPIC_LABEL, topic),
                  value: `${label(STATUS_LABEL, m.status)} · bağımsız ${m.independent_score}/100, destekli ${m.assisted_score}/100${
                    m.active_misconceptions.length > 0 ? ` · aktif yanılgı: ${m.active_misconceptions.length}` : ""
                  }`,
                })),
              ]}
            />
          </div>
        </SectionCard>
      )}
    </div>
  );
}
