import { useTeacherDashboard, evidenceState } from "../../features/teacher/evidence";
import { useTwin } from "../../features/twin/useTwin";
import { StatusMessage } from "../../ui";
import { AppShell, type NavItem } from "../layout/AppShell";
import { ContentReviewPage } from "./ContentReviewPage";
import { DemoPage } from "./DemoPage";
import { EvidencePage } from "./EvidencePage";
import { OverviewPage } from "./OverviewPage";
import { StudentProfilesPage } from "./StudentProfilesPage";

const HOME = "/ogretmen/genel-bakis";
const PROFILES = "/ogretmen/ogrenciler";
const EVIDENCE = "/ogretmen/kanitlar";
const CONTENT = "/ogretmen/icerikler";
const DEMO = "/ogretmen/demo";

export function TeacherPortal({ path }: { path: string }) {
  const { data, isPending, isError, refetch, isFetching } = useTeacherDashboard();
  const { data: twin } = useTwin();
  const waiting =
    data?.students
      .flatMap((s) => s.evidences)
      .filter((e) => evidenceState(e) === "needs_review").length ?? 0;

  const items: readonly NavItem[] = [
    { path: HOME, label: "Genel Bakış", icon: "chart" },
    { path: PROFILES, label: "Öğrenci Profilleri", icon: "user" },
    { path: EVIDENCE, label: "Öğrenme Kanıtları", icon: "doc", badge: waiting },
    { path: CONTENT, label: "İçerik Önerileri", icon: "book" },
    { path: DEMO, label: "Demo Ayarları", icon: "refresh" },
  ];
  const current = items.find((i) => i.path === path) ?? items[0];

  // These pages do not depend on the dashboard response.
  let page;
  if (current.path === DEMO) {
    page = <DemoPage />;
  } else if (current.path === PROFILES) {
    page = <StudentProfilesPage twin={twin} />;
  } else if (current.path === CONTENT) {
    page = <ContentReviewPage twin={twin} />;
  } else if (isPending) {
    page = <StatusMessage kind="loading">Panel yükleniyor...</StatusMessage>;
  } else if (isError) {
    page = (
      <StatusMessage kind="error" onRetry={() => refetch()} retryDisabled={isFetching}>
        Panel verisi alınamadı.
      </StatusMessage>
    );
  } else if (data.students.length === 0) {
    page = <StatusMessage kind="empty">Henüz öğrenci verisi yok.</StatusMessage>;
  } else {
    page = current.path === EVIDENCE ? <EvidencePage data={data} /> : <OverviewPage data={data} />;
  }

  return (
    <AppShell
      portalName="Öğretmen Portalı"
      notebookName="Gözlem Tahtası"
      menuLabel="Öğretmen menüsü"
      items={items}
      currentPath={current.path}
      theme="teacher"
      switchLink={{ href: "#/ogrenci/ana-sayfa", label: "Öğrenci portalına geç (demo)" }}
    >
      {page}
    </AppShell>
  );
}
