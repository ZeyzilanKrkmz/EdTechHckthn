import { Button, PageHeader, Tag } from "../../ui";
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
        eyebrow="Hesabım"
        title="Profilim"
        subtitle="Öğretmen kimliğin ve sorumlu olduğun sınıfın özeti."
      />
      <section className="teacher-section" aria-labelledby="teacher-card" data-testid="teacher-profile">
        <div className="profile-summary">
          <span className="profile-summary__avatar" aria-hidden="true">
            {persona.initials}
          </span>
          <h2 id="teacher-card">{persona.name}</h2>
          <Tag tone="info" icon="info">
            Demo hesabı
          </Tag>
        </div>
        <dl className="facts">
          <div>
            <dt>Rol</dt>
            <dd>{persona.role}</dd>
          </div>
          <div>
            <dt>Sınıf</dt>
            <dd>{persona.school}</dd>
          </div>
          <div>
            <dt>Öğrenci sayısı</dt>
            <dd data-testid="teacher-students">{students ?? "Yükleniyor veya alınamadı"}</dd>
          </div>
          <div>
            <dt>İncelemeni bekleyen kanıt</dt>
            <dd data-testid="teacher-waiting">{waiting}</dd>
          </div>
        </dl>
        <p>
          Yapay zekâ çıkarımları yalnızca öneridir; son karar her zaman sende. Bu demoda oturum açma ve profil
          düzenleme yok, bu yüzden bilgiler değiştirilemez.
        </p>
        <div>
          <Button href="#/ogretmen/kanitlar" icon="doc">
            Kanıtları incele
          </Button>
        </div>
      </section>
    </div>
  );
}
