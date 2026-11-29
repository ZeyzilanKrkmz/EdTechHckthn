import type { TeacherStudentCard } from "../../api/types";
import { DIFFICULTY_LABEL, FORMAT_LABEL, SIGNAL_LABEL, label } from "../../features/content/labels";
import { type ShownContent, shownContent } from "../../features/content/classContent";
import { hostOf, isVerifiedSource, teacherChecks } from "../../features/content/policy";
import { useClassContent } from "../../features/content/useClassContent";
import { MISCONCEPTION_LABEL } from "../../features/teacher/evidence";
import { useState } from "react";
import {
  Button,
  Disclosure,
  FactList,
  MetricStrip,
  PageHeader,
  RowItem,
  RowList,
  SearchField,
  SelectField,
  StatusMessage,
  Tag,
  Toolbar,
} from "../../ui";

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
  const checks = teacherChecks(rec, misconceptions);
  return (
    <RowItem
      testId={`review-${content.content_id}`}
      data={{ "data-students": students.length }}
      title={content.title}
      tag={
        <Tag tone="success" icon="check">
          {single ? "Bu öğrenciye gösteriliyor" : `${students.length} öğrenciye gösteriliyor`}
        </Tag>
      }
      meta={`${label(FORMAT_LABEL, content.format)} · ${label(DIFFICULTY_LABEL, content.difficulty)} · ${rec.score}/100`}
    >
      <p>
        {content.source_platform} · {rec.why}
      </p>
      <Disclosure summary="Ayrıntıları göster">
        <FactList
          facts={[
            { label: "Gösterilen öğrenciler", value: students.map((s) => s.name).join(", ") },
            { label: "İçerik kimliği", value: content.content_id },
            { label: "Kaynak adresi", value: hostOf(content.url) },
            { label: "Hedeflenen yanılgı", value: label(MISCONCEPTION_LABEL, content.target_misconception) },
          ]}
        />
        <h4>Teknik skor ayrıntıları</h4>
        <RowList label="Teknik skor ayrıntıları">
          {rec.matched_signals.map((signal) => (
            <RowItem
              key={signal.signal}
              title={label(SIGNAL_LABEL, signal.signal)}
              meta={`${signal.points > 0 ? "+" : ""}${signal.points}`}
            >
              {signal.detail}
            </RowItem>
          ))}
        </RowList>
        <h4>Kaynak ve eşleşme kontrolleri</h4>
        <RowList label="Kaynak ve eşleşme kontrolleri">
          {checks.map((check) => (
            <RowItem
              key={check.id}
              data={{ "data-ok": String(check.ok) }}
              tag={
                <Tag tone={check.ok ? "success" : "warning"} icon={check.ok ? "check" : "warning"}>
                  {check.ok ? "Uygun" : "Dikkat"}
                </Tag>
              }
              title={check.label}
            >
              {check.detail}
            </RowItem>
          ))}
        </RowList>
        {isVerifiedSource(content.url) ? (
          <Button href={content.url} variant="ghost" icon="arrow">
            Kaynağı aç: {content.title}
          </Button>
        ) : (
          <StatusMessage kind="info" testId={`demo-${content.content_id}`}>
            <strong>Demo içeriği:</strong> Bağlantı doğrulanmadığı için öğrenciye açılmaz.
          </StatusMessage>
        )}
      </Disclosure>
    </RowItem>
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
          <Toolbar label="İçerik filtreleri">
            <SearchField
              label="İçeriklerde ara"
              placeholder="Başlık veya kaynak ara"
              value={query}
              onChange={setQuery}
            />
            <SelectField
              label="Öğrenci"
              value={studentId}
              onChange={setStudentId}
              options={[
                { value: "all", label: "Tüm öğrenciler" },
                ...students.map((s) => ({ value: s.student_id, label: s.name })),
              ]}
            />
            <SelectField
              label="İçerik türü"
              value={format}
              onChange={setFormat}
              options={[{ value: "all", label: "Tümü" }, ...formats.map((f) => ({ value: f, label: label(FORMAT_LABEL, f) }))]}
            />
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
          </Toolbar>
          <p className="sr-only" aria-live="polite">
            {filtered.length} içerik
          </p>
          {filtered.length === 0 && (
            <StatusMessage kind="empty">Bu filtrelerle eşleşen içerik yok. Filtreleri temizleyip tekrar deneyin.</StatusMessage>
          )}
          <h2 className="sr-only">Öğrencilere gösterilen içerikler</h2>
          <RowList label="İçerik listesi">
            {filtered.map((item) => (
              <ContentDetailRow
                key={item.rec.content.content_id}
                item={item}
                misconceptions={misconceptionsOf(item)}
                single={studentId !== "all"}
              />
            ))}
          </RowList>
        </>
      )}
    </div>
  );
}
