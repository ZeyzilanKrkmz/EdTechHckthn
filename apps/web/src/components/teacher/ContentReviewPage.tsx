import type { TeacherStudentCard } from "../../api/types";
import { DIFFICULTY_LABEL, FORMAT_LABEL, SIGNAL_LABEL, label } from "../../features/content/labels";
import { type ShownContent, shownContent } from "../../features/content/classContent";
import { hostOf, isVerifiedSource, teacherChecks } from "../../features/content/policy";
import { useClassContent } from "../../features/content/useClassContent";
import { MISCONCEPTION_LABEL } from "../../features/teacher/evidence";
import { useId, useState } from "react";
import { Button, Icon, MetricStrip, PageHeader, StatusMessage, Tag } from "../../ui";
import "./TeacherPages.css";

function activeMisconceptions(card: TeacherStudentCard | undefined): string[] {
  return card?.topic_mastery?.sivi_basinci?.active_misconceptions ?? [];
}

function ContentDetailRow({
  item,
  misconceptions,
  single,
}: {
  item: ShownContent;
  misconceptions: string[];
  single: boolean;
}) {
  const { rec, students } = item;
  const { content } = rec;
  const [open, setOpen] = useState(false);
  const panelId = useId();
  const checks = teacherChecks(rec, misconceptions);
  return (
    <li className="content-review fx-soft" data-testid={`review-${content.content_id}`} data-students={students.length}>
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
            <Tag tone="success" icon="check">
              {single ? "Bu öğrenciye gösteriliyor" : `${students.length} öğrenciye gösteriliyor`}
            </Tag>
          </span>
          <span className="content-review__meta">
            <span>{label(FORMAT_LABEL, content.format)}</span>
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
            <div><dt>Gösterilen öğrenciler</dt><dd>{students.map((s) => s.name).join(", ")}</dd></div>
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
              <h4 id={`checks-${content.content_id}`}>Kaynak ve eşleşme kontrolleri</h4>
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

export function ContentReviewPage() {
  const { students, perStudent, all, isPending, isError, isFetching, refetch } = useClassContent("sivi_basinci");
  const [studentId, setStudentId] = useState("all");
  const [query, setQuery] = useState("");
  const [format, setFormat] = useState("all");
  const cards = new Map(students.map((s) => [s.student_id, s]));
  const items =
    studentId === "all" ? all : shownContent(perStudent.filter((p) => p.student.student_id === studentId));
  const formats = [...new Set(all.map((i) => i.rec.content.format))];
  const needle = query.trim().toLocaleLowerCase("tr-TR");
  const filtered = items.filter(({ rec }) => {
    if (format !== "all" && rec.content.format !== format) return false;
    if (!needle) return true;
    return `${rec.content.title} ${rec.content.source_platform}`.toLocaleLowerCase("tr-TR").includes(needle);
  });
  const filtering = needle !== "" || studentId !== "all" || format !== "all";
  const misconceptionsOf = (item: ShownContent) => [
    ...new Set(item.students.flatMap((s) => activeMisconceptions(cards.get(s.id)))),
  ];

  return (
    <div className="stack">
      <PageHeader
        id="content-review-title"
        eyebrow="İçerik kontrolü"
        title="İçerik Önerileri"
        subtitle="Öğrencilerinize gösterilen içerikler"
      />
      <StatusMessage kind="info">
        Öğrencilerinize en uygun içerikleri seçip sunuyoruz; aşağıdan inceleyebilirsiniz.
      </StatusMessage>
      {isPending && <StatusMessage kind="loading">İçerikler yükleniyor...</StatusMessage>}
      {isError && (
        <StatusMessage kind="error" onRetry={refetch} retryDisabled={isFetching}>
          İçerik önerileri alınamadı.
        </StatusMessage>
      )}
      {!isPending && !isError && (
        <>
          <MetricStrip
            label="İçerik özeti"
            items={[
              { label: "Gösterilen içerik", value: items.length },
              {
                label: studentId === "all" ? "Öğrenci" : "Seçili öğrenci",
                value: studentId === "all" ? students.length : 1,
              },
            ]}
          />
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
              <span>Öğrenci</span>
              <select className="ui-input" value={studentId} onChange={(e) => setStudentId(e.target.value)}>
                <option value="all">Tüm öğrenciler</option>
                {students.map((s) => (
                  <option key={s.student_id} value={s.student_id}>
                    {s.name}
                  </option>
                ))}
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
                  setStudentId("all");
                  setFormat("all");
                }}
              >
                Filtreleri temizle
              </Button>
            )}
          </div>
          <p className="toolbar__count" aria-live="polite">
            {filtered.length} içerik
          </p>
          {filtered.length === 0 && (
            <StatusMessage kind="empty">Bu filtrelerle eşleşen içerik yok. Filtreleri temizleyip tekrar deneyin.</StatusMessage>
          )}
          <h2 className="sr-only">Öğrencilere gösterilen içerikler</h2>
          <ul className="content-review-list">
            {filtered.map((item) => (
              <ContentDetailRow
                key={item.rec.content.content_id}
                item={item}
                misconceptions={misconceptionsOf(item)}
                single={studentId !== "all"}
              />
            ))}
          </ul>
        </>
      )}
    </div>
  );
}
