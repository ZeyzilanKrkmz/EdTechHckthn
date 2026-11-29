import { useClassDashboard, useTeacherDashboard } from "../../features/teacher/evidence";
import { useNewAnalysis } from "../../features/teacher/newAnalysis";
import { useTwin } from "../../features/twin/useTwin";
import { LoadingSkeleton, PageTransition, ProfileMenu, StatusMessage, useToast } from "../../ui";
import { profileItems } from "../layout/profileItems";
import { AppShell } from "../layout/AppShell";
import { Sidebar, type NavItem } from "../layout/Sidebar";
import { ClassOutcomesPage } from "./ClassOutcomesPage";
import classStudents from "../../mocks/teacherAi/class_students.json";
import { ClassAiPage } from "./ClassAiPage";
import { ContentReviewPage } from "./ContentReviewPage";
import { DemoPage } from "./DemoPage";
import { EvidencePage } from "./EvidencePage";
import { ExamUploadPage } from "./ExamUploadPage";
import { StudentAnalysis } from "./StudentAnalysis";
import { OverviewPage } from "./OverviewPage";
import { StudentProfilesPage } from "./StudentProfilesPage";
import { TeacherProfilePage } from "./TeacherProfilePage";

const HOME = "/ogretmen/genel-bakis";
const PROFILES = "/ogretmen/ogrenciler";
const EVIDENCE = "/ogretmen/kanitlar";
const CONTENT = "/ogretmen/icerikler";
const EXAMS = "/ogretmen/sinavlar";
const CLASS_SUMMARY = "/ogretmen/sinif";
const DEMO = "/ogretmen/demo";
const PROFILE = "/ogretmen/profil";
const CLASS_AI = "/ogretmen/sinif-analizi";

/** Demo persona: the build has no sign-in, so the teacher identity is a fixed sample. */
const TEACHER = { name: "Demo Öğretmen", initials: "DÖ", role: "Fen Bilimleri Öğretmeni", school: "8-A · Demo Okulu" };

/** Genel Bakis reads the whole class; the other pages keep the demo student's own dashboard. */
function OverviewScreen({ query }: { query: ReturnType<typeof useClassDashboard> }) {
  if (query.isPending) return <LoadingSkeleton label="Öğretmen paneli yükleniyor" />;
  if (query.isError)
    return (
      <StatusMessage kind="error" onRetry={() => query.refetch()} retryDisabled={query.isFetching}>
        Panel verisi alınamadı.
      </StatusMessage>
    );
  if (query.data.students.length === 0) return <StatusMessage kind="empty">Henüz öğrenci verisi yok.</StatusMessage>;
  return <OverviewPage data={query.data} />;
}

export function TeacherPortal({ path }: { path: string }) {
  const toast = useToast();
  const newAnalysis = useNewAnalysis();
  const { data, isPending, isError, refetch, isFetching } = useTeacherDashboard();
  const classQuery = useClassDashboard();
  const { data: twin } = useTwin();
  const waiting =
    data?.students
      .flatMap((s) => s.evidences)
      .length ?? 0;

  const items: readonly NavItem[] = [
    { path: HOME, label: "Genel Bakış", icon: "chart" },
    { path: CLASS_AI, label: "Sınıf Analizi", icon: "chart" },
    { path: PROFILES, label: "Öğrenci Profilleri", icon: "user" },
    { path: EVIDENCE, label: "Öğrenme Kanıtları", icon: "doc", badge: waiting },
    { path: CONTENT, label: "İçerik Önerileri", icon: "book" },
    { path: EXAMS, label: "Sınav Sonuçları", icon: "tasks" },
    { path: CLASS_SUMMARY, label: newAnalysis ? "Sınıf Kazanımları · Yeni analiz" : "Sınıf Kazanımları", icon: "chart" },
    { path: DEMO, label: "Demo Ayarları", icon: "refresh" },
  ];
  const current = items.find((i) => i.path === path) ?? items[0];

  // These pages do not depend on the dashboard response.
  const onProfile = path === PROFILE;
  let page;
  if (onProfile) {
    page = <TeacherProfilePage persona={TEACHER} waiting={waiting} students={data?.students.length} />;
  } else if (current.path === CLASS_SUMMARY) {
    page = <ClassOutcomesPage />;
  } else if (current.path === EXAMS) {
    page = (
      <div className="stack">
        <ExamUploadPage />
        <StudentAnalysis students={classQuery.data?.students ?? []} />
      </div>
    );
  } else if (current.path === CLASS_AI) {
    page = <ClassAiPage names={classStudents} />;
  } else if (current.path === DEMO) {
    page = <DemoPage />;
  } else if (current.path === PROFILES) {
    page = <StudentProfilesPage twin={twin} />;
  } else if (current.path === CONTENT) {
    page = <ContentReviewPage />;
  } else if (current.path === HOME) {
    page = <OverviewScreen query={classQuery} />;
  } else if (isPending) {
    page = <LoadingSkeleton label="Öğretmen paneli yükleniyor" />;
  } else if (isError) {
    page = (
      <StatusMessage kind="error" onRetry={() => refetch()} retryDisabled={isFetching}>
        Panel verisi alınamadı.
      </StatusMessage>
    );
  } else if (data.students.length === 0) {
    page = <StatusMessage kind="empty">Henüz öğrenci verisi yok.</StatusMessage>;
  } else {
    page = <EvidencePage data={data} />;
  }

  return (
    <AppShell
      theme="teacher"
      sidebar={
        <Sidebar
          portalName="Öğretmen Portalı"
          atlasName="Gözlem Atlası"
          menuLabel="Öğretmen menüsü"
          items={items}
          currentPath={onProfile ? PROFILE : current.path}
          profile={
            <ProfileMenu
              triggerLabel={`${TEACHER.name} profil menüsü`}
              avatar={<span aria-hidden="true">{TEACHER.initials}</span>}
              name={TEACHER.name}
              subtitle={`${TEACHER.role} · ${TEACHER.school}`}
              items={profileItems("teacher", (m) => toast.show("info", m))}
            />
          }
          switchLink={{ href: "#/ogrenci/ana-sayfa", label: "Öğrenci portalına geç (demo)" }}
        />
      }
    >
      <PageTransition routeKey={path}>{page}</PageTransition>
    </AppShell>
  );
}
