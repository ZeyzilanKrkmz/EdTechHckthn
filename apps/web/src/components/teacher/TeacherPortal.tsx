import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../api/client";
import type { TeacherDashboardResponse, TeacherStudentSummary } from "../../api/types";
import { label } from "../../features/content/labels";
import {
  STATUS_LABEL,
  TOPIC_LABEL,
  evidenceState,
  useTeacherDashboard,
} from "../../features/teacher/evidence";
import { AppShell, type NavItem } from "../layout/AppShell";
import { Icon } from "../Icon";
import { EvidenceCard } from "./EvidenceCard";
import "./TeacherView.css";

const TEACHER_HOME = "/ogretmen/genel-bakis";
const EVIDENCE = "/ogretmen/kanitlar";
const DEMO = "/ogretmen/demo";

function AiNotice() {
  return (
    <p className="notice" data-testid="ai-notice">
      Bu panelde yapay zekâ çıkarımları yalnızca öneridir, kesin karar değildir. Son karar
      öğretmene aittir. Tek bir kanıt yeterlilik anlamına gelmez.
    </p>
  );
}

function studentTitle(s: TeacherStudentSummary): string {
  return `${s.name} · ${label(TOPIC_LABEL, s.topic)}`;
}

function OverviewPage({ data }: { data: TeacherDashboardResponse }) {
  const evidences = data.students.flatMap((s) => s.evidences);
  const waiting = evidences.filter((e) => evidenceState(e) === "needs_review").length;
  return (
    <div className="stack">
      <section className="card" aria-labelledby="overview-title">
        <h1 id="overview-title">Genel Bakış</h1>
        <AiNotice />
        <p className="teacher-student__status">
          {evidences.length} öğrenme kanıtı, {waiting} tanesi incelemenizi bekliyor.
        </p>
      </section>
      {data.students.map((s) => (
        <section key={s.student_id} className="card" aria-labelledby={`ov-${s.student_id}`}>
          <h2 id={`ov-${s.student_id}`}>{studentTitle(s)}</h2>
          <p className="teacher-student__status">Durum: {label(STATUS_LABEL, s.status)}</p>
          <div className="scores">
            <div className="score" data-testid="score-independent">
              <span className="score__label">Bağımsız skor</span>
              <strong className="score__value">{s.independent_score}</strong>
              <span className="score__note">Öğrencinin tek başına yaptığı performans</span>
            </div>
            <div className="score" data-testid="score-assisted">
              <span className="score__label">Yardımlı skor</span>
              <strong className="score__value">{s.assisted_score}</strong>
              <span className="score__note">
                Destekle yapılan performans; bağımsız becerinin yerine geçmez
              </span>
            </div>
          </div>
          <a className="btn btn--link" href={`#${EVIDENCE}`}>
            Kanıtları incele
          </a>
        </section>
      ))}
    </div>
  );
}

function EvidencePage({ data }: { data: TeacherDashboardResponse }) {
  return (
    <div className="stack">
      <section className="card" aria-labelledby="evidence-title">
        <h1 id="evidence-title">Öğrenme Kanıtları</h1>
        <AiNotice />
      </section>
      {data.students.map((s) => (
        <section key={s.student_id} className="card" aria-labelledby={`ev-${s.student_id}`}>
          <h2 id={`ev-${s.student_id}`}>{studentTitle(s)}</h2>
          {s.evidences.length === 0 ? (
            <p className="status" data-testid="evidence-empty">
              Henüz kanıt yok. Öğrenci simülasyonu tamamlayınca kanıt burada görünür.
            </p>
          ) : (
            <ul className="evidence-list">
              {s.evidences.map((e) => (
                <EvidenceCard key={e.evidence_id} evidence={e} />
              ))}
            </ul>
          )}
        </section>
      ))}
    </div>
  );
}

function DemoPage() {
  const queryClient = useQueryClient();
  const reset = useMutation({
    mutationFn: () => api.resetDemo(),
    onSuccess: () => queryClient.invalidateQueries(),
  });
  return (
    <section className="card" aria-labelledby="demo-title">
      <h1 id="demo-title">Demo Ayarları</h1>
      <p>Ece'nin verilerini ve öğrenme kanıtlarını başlangıç durumuna döndürür.</p>
      <div className="teacher-demo">
        <button className="btn" onClick={() => reset.mutate()} disabled={reset.isPending}>
          <Icon name="refresh" /> {reset.isPending ? "Sıfırlanıyor..." : "Demoyu sıfırla"}
        </button>
        {reset.isSuccess && <span role="status">Demo başlangıç durumuna döndü.</span>}
        {reset.isError && (
          <span className="status status--error" role="alert">
            Sıfırlanamadı, tekrar dene.
          </span>
        )}
      </div>
    </section>
  );
}

export function TeacherPortal({ path }: { path: string }) {
  const { data, isPending, isError, refetch, isFetching } = useTeacherDashboard();
  const waiting =
    data?.students
      .flatMap((s) => s.evidences)
      .filter((e) => evidenceState(e) === "needs_review").length ?? 0;

  const items: readonly NavItem[] = [
    { path: TEACHER_HOME, label: "Genel Bakış", icon: "chart" },
    { path: EVIDENCE, label: "Öğrenme Kanıtları", icon: "doc", badge: waiting },
    { path: DEMO, label: "Demo Ayarları", icon: "refresh" },
  ];
  const current = items.find((i) => i.path === path) ?? items[0];

  let page;
  if (current.path === DEMO) {
    page = <DemoPage />;
  } else if (isPending) {
    page = <p className="status" role="status">Panel yükleniyor...</p>;
  } else if (isError) {
    page = (
      <div className="status status--error" role="alert">
        <p>Panel verisi alınamadı.</p>
        <button className="btn" onClick={() => refetch()} disabled={isFetching}>
          Tekrar dene
        </button>
      </div>
    );
  } else if (data.students.length === 0) {
    page = <p className="status">Henüz öğrenci verisi yok.</p>;
  } else {
    page = current.path === EVIDENCE ? <EvidencePage data={data} /> : <OverviewPage data={data} />;
  }

  return (
    <AppShell
      portalName="Öğretmen Portalı"
      menuLabel="Öğretmen menüsü"
      items={items}
      currentPath={current.path}
      switchLink={{ href: "#/ogrenci/ana-sayfa", label: "Öğrenci portalına geç (demo)" }}
    >
      {page}
    </AppShell>
  );
}
