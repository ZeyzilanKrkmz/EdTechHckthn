import { Button, FactList, PageHeader, ProfileSummary, SectionCard, Tag } from "../../ui";
import "./TeacherPages.css";

export interface TeacherPersona {
  name: string;
  initials: string;
  role: string;
  school: string;
}

/**
 * The teacher's own profile. The build has no sign-in, so the persona is a fixed demo identity and
 * nothing here can be edited: the page says so instead of showing fake form fields.
 */
export function TeacherProfilePage({
  persona,
  waiting,
  students,
}: {
  persona: TeacherPersona;
  /** Evidence items that need the teacher's review. */
  waiting: number;
  /** Students in the dashboard; undefined while it loads or when it failed. */
  students: number | undefined;
}) {
  return (
    <div className="stack">
      <PageHeader
        id="teacher-profile-title"
        title="Profilim"
        subtitle="Öğretmen kimliğin ve sorumlu olduğun sınıfın özeti."
      />
      <SectionCard
        id="teacher-card"
        title={persona.name}
        testId="teacher-profile"
        action={
          <Button href="#/ogretmen/kanitlar" icon="doc">
            Kanıtları incele
          </Button>
        }
      >
        <div className="stack">
          <ProfileSummary
            initials={persona.initials}
            name={persona.role}
            detail={persona.school}
            tag={
              <Tag tone="info" icon="info">
                Demo hesabı
              </Tag>
            }
          />
          <FactList
            facts={[
              { label: "Rol", value: persona.role },
              { label: "Sınıf", value: persona.school },
              { label: "Öğrenci sayısı", value: students ?? "Yükleniyor veya alınamadı", testId: "teacher-students" },
              { label: "İncelemeni bekleyen kanıt", value: waiting, testId: "teacher-waiting" },
            ]}
          />
          <p>
            Yapay zekâ çıkarımları yalnızca öneridir; son karar her zaman sende. Bu demoda oturum açma ve profil
            düzenleme yok, bu yüzden bilgiler değiştirilemez.
          </p>
        </div>
      </SectionCard>
    </div>
  );
}
