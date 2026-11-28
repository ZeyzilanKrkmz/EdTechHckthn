import { useKikoChat } from "../../features/chat/useKikoChat";
import { STUDENT_NAV } from "../../features/navigation/studentNav";
import { DEMO_STUDENT_ID, useTwin } from "../../features/twin/useTwin";
import { StatusMessage } from "../../ui";
import { AppShell } from "../layout/AppShell";
import { KikoMascot } from "../KikoMascot";
import { BadgesPage } from "./BadgesPage";
import { RecommendedContent } from "./ContentCards";
import { HomePage } from "./HomePage";
import { MissionPage } from "./MissionPage";
import { PlanetPage } from "./PlanetPage";

export function StudentPortal({ path }: { path: string }) {
  const { data: twin, isPending, isError, refetch } = useTwin();
  const chat = useKikoChat(DEMO_STUDENT_ID);
  const current = STUDENT_NAV.find((i) => i.path === path) ?? STUDENT_NAV[0];

  let page;
  if (isPending) {
    page = <StatusMessage kind="loading">Yükleniyor...</StatusMessage>;
  } else if (isError) {
    page = (
      <StatusMessage kind="error" onRetry={() => refetch()}>
        Veriler alınamadı.
      </StatusMessage>
    );
  } else if (current.path === "/ogrenci/gezegenim") {
    page = <PlanetPage twin={twin} />;
  } else if (current.path === "/ogrenci/gorevlerim") {
    page = <MissionPage chat={chat} />;
  } else if (current.path === "/ogrenci/rozetlerim") {
    page = <BadgesPage twin={twin} />;
  } else if (current.path === "/ogrenci/oneriler") {
    page = <RecommendedContent twin={twin} />;
  } else {
    page = <HomePage twin={twin} />;
  }

  return (
    <AppShell
      portalName="Öğrenci Portalı"
      notebookName="Keşif Günlüğü"
      menuLabel="Öğrenci menüsü"
      items={STUDENT_NAV}
      currentPath={current.path}
      theme="student"
      sidebarTop={twin && <KikoMascot mood={chat.mood ?? twin.kiko_state.mood} />}
      switchLink={{ href: "#/ogretmen/genel-bakis", label: "Öğretmen portalına geç (demo)" }}
    >
      {page}
    </AppShell>
  );
}
