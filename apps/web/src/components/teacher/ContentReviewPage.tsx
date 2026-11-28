import type { Recommendation, StudentTwin } from "../../api/types";
import { DIFFICULTY_LABEL, FORMAT_LABEL, SIGNAL_LABEL, label } from "../../features/content/labels";
import {
  STUDENT_MAX_CARDS,
  hostOf,
  isVerifiedSource,
  studentRecommendations,
  teacherChecks,
} from "../../features/content/policy";
import { useRecommendations } from "../../features/content/useRecommendations";
import { MISCONCEPTION_LABEL } from "../../features/teacher/evidence";
import { masteryOf } from "../../features/twin/mastery";
import { useId, useState } from "react";
import { Button, Icon, MetricStrip, PageHeader, StatusMessage, Tag } from "../../ui";
import "./TeacherPages.css";

function ContentDetailRow({
  rec,
  twin,
  visibleToStudent,
}: {
  rec: Recommendation;
  twin: StudentTwin;
  visibleToStudent: boolean;
}) {
  const { content } = rec;
  const [open, setOpen] = useState(false);
  const panelId = useId();
  const checks = teacherChecks(
    rec,
    twin.learning_profile.attention_span_min,
    masteryOf(twin).active_misconceptions,
  );
  return (
    <li className="content-review fx-soft" data-testid={`review-${content.content_id}`} data-visible={visibleToStudent}>
      <h3 className="content-review__heading">
        <button
          type="button"
          className="content-review__trigger"
          aria-expanded={open}
          aria-controls={panelId}
          onClick={() => setOpen((v) => !v)}
        >
          <span className="content-review__title">
            <strong>{content.title}</strong>
            <span>{content.source_platform}</span>
          </span>
          <span className="content-review__status">
            <Tag tone={visibleToStudent ? "success" : "warning"} icon={visibleToStudent ? "check" : "lock"}>
              {visibleToStudent ? "Öğrenciye gösterilir" : "Öğrenciden gizlenir"}
            </Tag>
          </span>
          <span className="content-review__meta">
            <span>{label(FORMAT_LABEL, content.format)}</span>
            <span>{content.duration_min} dk</span>
            <span>{label(DIFFICULTY_LABEL, content.difficulty)}</span>
            <strong>{rec.score}/100</strong>
          </span>
          <span className="content-review__reason">{rec.why}</span>
          <span className="content-review__chevron" aria-hidden="true">
            <Icon name="chevron" />
          </span>
        </button>
      </h3>
      <div id={panelId} className={`content-review__panel${open ? " content-review__panel--open" : ""}`} inert={!open}>
        <div className="content-review__detail">
          <dl className="facts content-review__facts">
            <div><dt>İçerik kimliği</dt><dd>{content.content_id}</dd></div>
            <div><dt>Kaynak adresi</dt><dd>{hostOf(content.url)}</dd></div>
            <div><dt>Hedeflenen yanılgı</dt><dd>{label(MISCONCEPTION_LABEL, content.target_misconception)}</dd></div>
          </dl>
          <div className="content-review__technical">
            <section aria-labelledby={`signals-${content.content_id}`}>
              <h4 id={`signals-${content.content_id}`}>Teknik skor ayrıntıları</h4>
              <ul className="signal-list">
                {rec.matched_signals.map((signal) => (
                  <li key={signal.signal}>
                    <span>{label(SIGNAL_LABEL, signal.signal)}</span>
                    <strong>{signal.points > 0 ? "+" : ""}{signal.points}</strong>
                    <span>{signal.detail}</span>
                  </li>
                ))}
              </ul>
            </section>
            <section aria-labelledby={`checks-${content.content_id}`}>
              <h4 id={`checks-${content.content_id}`}>Kaynak ve süre kontrolleri</h4>
              <ul className="checks">
                {checks.map((check) => (
                  <li key={check.id} className={`check ${check.ok ? "" : "check--bad"}`} data-ok={check.ok}>
                    <Icon name={check.ok ? "check" : "warning"} />
                    <span>{check.label}: {check.detail}</span>
                  </li>
                ))}
              </ul>
            </section>
          </div>
          <div className="content-review__action">
            {isVerifiedSource(content.url) ? (
              <Button href={content.url} variant="ghost" icon="arrow">Kaynağı aç: {content.title}</Button>
            ) : (
              <p data-testid={`demo-${content.content_id}`}><strong>Demo içeriği:</strong> Bağlantı doğrulanmadığı için öğrenciye açılmaz.</p>
            )}
          </div>
        </div>
      </div>
    </li>
  );
}

export function ContentReviewPage({ twin }: { twin: StudentTwin | undefined }) {
  const { data, isPending, isError, refetch, isFetching } = useRecommendations(twin?.student_id ?? "", "sivi_basinci");
  const span = twin?.learning_profile.attention_span_min ?? 0;
  const all = data?.recommendations ?? [];
  const visibleIds = new Set(studentRecommendations(all, span).map((r) => r.content.content_id));
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState<"all" | "shown" | "hidden">("all");
  const [format, setFormat] = useState("all");
  const formats = [...new Set(all.map((r) => r.content.format))];
  const needle = query.trim().toLocaleLowerCase("tr-TR");
  const filtered = all.filter((rec) => {
    const shown = visibleIds.has(rec.content.content_id);
    if (status === "shown" && !shown) return false;
    if (status === "hidden" && shown) return false;
    if (format !== "all" && rec.content.format !== format) return false;
    if (!needle) return true;
    return `${rec.content.title} ${rec.content.source_platform}`.toLocaleLowerCase("tr-TR").includes(needle);
  });
  const filtering = needle !== "" || status !== "all" || format !== "all";

  return (
    <div className="stack">
      <PageHeader
        id="content-review-title"
        eyebrow="İçerik kontrolü"
        title="İçerik Önerileri"
        subtitle="Sistemin Ece için seçtiği içerikleri, görünürlük kararını ve teknik gerekçeyi tek listede inceleyin."
      />
      <aside className="policy-band" aria-labelledby="rules-title">
        <div>
          <h2 id="rules-title">Öğrenci ekranı kuralları</h2>
          <p>Yalnızca {span} dakikaya sığan en fazla {STUDENT_MAX_CARDS} içerik gösterilir. Skor, içerik kimliği ve teknik sinyaller öğretmen görünümünde kalır.</p>
        </div>
        <Icon name="shield" />
      </aside>
      {isPending && twin && <StatusMessage kind="loading">İçerikler yükleniyor...</StatusMessage>}
      {isError && <StatusMessage kind="error" onRetry={() => refetch()} retryDisabled={isFetching}>İçerik önerileri alınamadı.</StatusMessage>}
      {data && (
        <>
          <MetricStrip label="İçerik özeti" items={[
            { label: "Sistemin önerdiği", value: all.length },
            { label: "Öğrenciye gösterilen", value: visibleIds.size },
            { label: "Kuralla gizlenen", value: all.length - visibleIds.size },
          ]} />
          <div className="toolbar" role="search" aria-label="İçerik filtreleri">
            <label className="toolbar__search">
              <span className="sr-only">İçeriklerde ara</span>
              <Icon name="search" />
              <input
                type="search"
                className="ui-input"
                placeholder="Başlık veya kaynak ara"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
            </label>
            <label className="toolbar__select">
              <span>Durum</span>
              <select className="ui-input" value={status} onChange={(e) => setStatus(e.target.value as typeof status)}>
                <option value="all">Tümü</option>
                <option value="shown">Öğrenciye gösterilir</option>
                <option value="hidden">Öğrenciden gizlenir</option>
              </select>
            </label>
            <label className="toolbar__select">
              <span>İçerik türü</span>
              <select className="ui-input" value={format} onChange={(e) => setFormat(e.target.value)}>
                <option value="all">Tümü</option>
                {formats.map((f) => (
                  <option key={f} value={f}>
                    {label(FORMAT_LABEL, f)}
                  </option>
                ))}
              </select>
            </label>
            {filtering && (
              <Button
                variant="ghost"
                icon="close"
                onClick={() => {
                  setQuery("");
                  setStatus("all");
                  setFormat("all");
                }}
              >
                Filtreleri temizle
              </Button>
            )}
          </div>
          <p className="toolbar__count" aria-live="polite">
            {filtered.length} / {all.length} içerik gösteriliyor
          </p>
          {filtered.length === 0 && (
            <StatusMessage kind="empty">Bu filtrelerle eşleşen içerik yok. Filtreleri temizleyip tekrar deneyin.</StatusMessage>
          )}
          {twin && <ul className="content-review-list">
            {filtered.map((rec) => <ContentDetailRow key={rec.content.content_id} rec={rec} twin={twin} visibleToStudent={visibleIds.has(rec.content.content_id)} />)}
          </ul>}
        </>
      )}
    </div>
  );
}
