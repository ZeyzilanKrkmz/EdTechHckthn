import type { StudentTwin } from "../../api/types";
import { useKikoChat } from "../../features/chat/useKikoChat";
import { DEMO_STUDENT_ID, useTwin } from "../../features/twin/useTwin";
import { STUDENT_NAV } from "../../features/navigation/studentNav";
import { AppShell } from "../layout/AppShell";
import { KikoMascot } from "../KikoMascot";
import { BarosMap } from "./BarosMap";
import { ContentCards } from "./ContentCards";
import { KikoChat } from "./KikoChat";

function HomePage({ twin }: { twin: StudentTwin }) {
  const topic = twin.topic_mastery.sivi_basinci;
  const done = topic.status === "mastered";
  return (
    <div className="stack">
      <section className="card" aria-labelledby="home-title">
        <h1 id="home-title">Merhaba {twin.name}!</h1>
        <p>Baros Gezegeni'nde keşfetmeye devam edelim.</p>
        <p>Bağımsız skor: {topic.independent_score}</p>
        <p>Yardımlı skor: {topic.assisted_score}</p>
      </section>
      <section className="card" aria-labelledby="next-title">
        <h2 id="next-title">{done ? "Görevi tamamladın" : "Sıradaki görevin"}</h2>
        <p>
          {done
            ? "Derin Deniz görevini kendi başına tamamladın. Gezegeninde sis kalktı!"
            : "Derin Deniz Üssü: Baraj duvarı en altta neden daha kalın yapılır? Kiko ile birlikte keşfet."}
        </p>
        <a
          className="btn btn--link"
          href={done ? "#/ogrenci/gezegenim" : "#/ogrenci/gorevlerim"}
        >
          {done ? "Gezegenime git" : "Göreve başla"}
        </a>
      </section>
    </div>
  );
}

export function StudentPortal({ path }: { path: string }) {
  const { data: twin, isPending, isError, refetch } = useTwin();
  const chat = useKikoChat(DEMO_STUDENT_ID);
  const current = STUDENT_NAV.find((i) => i.path === path) ?? STUDENT_NAV[0];

  let page;
  if (isPending) {
    page = <p className="status" role="status">Yükleniyor...</p>;
  } else if (isError) {
    page = (
      <div className="status status--error" role="alert">
        <p>Veriler alınamadı.</p>
        <button className="btn" onClick={() => refetch()}>
          Tekrar dene
        </button>
      </div>
    );
  } else if (current.path === "/ogrenci/gezegenim") {
    page = <BarosMap twin={twin} />;
  } else if (current.path === "/ogrenci/gorevlerim") {
    page = <KikoChat chat={chat} />;
  } else if (current.path === "/ogrenci/oneriler") {
    page = <ContentCards studentId={twin.student_id} topic="sivi_basinci" />;
  } else {
    page = <HomePage twin={twin} />;
  }

  return (
    <AppShell
      portalName="Öğrenci Portalı"
      menuLabel="Öğrenci menüsü"
      items={STUDENT_NAV}
      currentPath={current.path}
      sidebarTop={twin && <KikoMascot mood={chat.mood ?? twin.kiko_state.mood} />}
      switchLink={{ href: "#/ogretmen/genel-bakis", label: "Öğretmen portalına geç (demo)" }}
    >
      {page}
    </AppShell>
  );
}
