import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { oyssApi } from "../../api/oyss";
import type { ExamFileStatus, ExamPreviewRow } from "../../api/types";
import { checkExamFiles, type FileSelection } from "../../features/teacher/examFiles";
import { setNewAnalysis } from "../../features/teacher/newAnalysis";
import { Button, Disclosure, FileField, PageHeader, RowItem, RowList, SectionCard, StatusMessage, Tag, type TagTone } from "../../ui";
import { ExamChart, StudentAnalysis } from "./StudentAnalysis";
import "./TeacherPages.css";

/** The demo has one class (K-021); there is no class list endpoint. */
export const CLASS_ID = "cls_8a";

const STATUS: Record<ExamFileStatus, { label: string; tone: TagTone }> = {
  ready: { label: "Kaydedilebilir", tone: "info" },
  saved: { label: "Kaydedildi", tone: "success" },
  unmatched: { label: "Ad eşleşmedi", tone: "warning" },
  already_imported: { label: "Daha önce yüklendi", tone: "neutral" },
  already_has_result: { label: "Sonuç zaten var", tone: "neutral" },
  changed_since_preview: { label: "Dosya değişti", tone: "warning" },
  unreadable: { label: "Okunamadı", tone: "danger" },
};

const XLSX_ACCEPT = ".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";

const NOTHING_SELECTED: FileSelection = { accepted: [], problems: [] };

export function ExamUploadPage() {
  const queryClient = useQueryClient();
  const [selection, setSelection] = useState(NOTHING_SELECTED);
  // Row positions the teacher took out; rows come back in the order the files were sent.
  const [excluded, setExcluded] = useState<ReadonlySet<number>>(new Set());
  const [showAnalysis, setShowAnalysis] = useState(false);

  const preview = useMutation({ mutationFn: (files: File[]) => oyssApi.preview(CLASS_ID, files) });
  const confirm = useMutation({
    mutationFn: (items: { file: File; sha256: string }[]) => oyssApi.confirm(CLASS_ID, items),
    onSuccess: (result) => {
      if (result.saved_count > 0) setNewAnalysis(true);
      void queryClient.invalidateQueries({ queryKey: ["student-outcomes"] });
      return queryClient.invalidateQueries({ queryKey: ["class-outcomes"] });
    },
  });

  const busy = preview.isPending || confirm.isPending;
  const rows = preview.data?.rows ?? [];
  const chosen = rows.flatMap((row, index) =>
    row.status === "ready" && !excluded.has(index)
      ? [{ file: selection.accepted[index], sha256: row.sha256 }]
      : [],
  );
  // The students whose results were just saved, named as in their reports.
  const saved = (confirm.data?.rows ?? []).flatMap((row) =>
    row.status === "saved" && row.student_id
      ? [{ student_id: row.student_id, name: rows.find((r) => r.student_id === row.student_id)?.full_name ?? row.file_name }]
      : [],
  );

  // Nothing new to save, but these students' results are already stored and counted.
  const recorded =
    preview.data && preview.data.ready_count === 0
      ? rows.flatMap((row) =>
          (row.status === "already_imported" || row.status === "already_has_result") && row.student_id
            ? [{ student_id: row.student_id, name: row.full_name ?? row.file_name }]
            : [],
        )
      : [];
  const analysed = confirm.data ? saved : recorded;
  const actions = (
    <div className="exam-actions">
      <Button icon="chart" onClick={() => setShowAnalysis((shown) => !shown)} aria-expanded={showAnalysis}>
        {showAnalysis ? "Bireysel analizi gizle" : "Bireysel analizi gör"}
      </Button>
      <Button variant="secondary" href="#/ogretmen/sinif">
        Sınıf özetini aç
      </Button>
    </div>
  );

  function clearResults() {
    setExcluded(new Set());
    setShowAnalysis(false);
    preview.reset();
    confirm.reset();
  }

  function select(files: File[]) {
    setSelection(checkExamFiles(files));
    clearResults();
  }

  function toggle(index: number) {
    const next = new Set(excluded);
    if (!next.delete(index)) next.add(index);
    setExcluded(next);
  }

  return (
    <div className="stack">
      <PageHeader
        id="exam-upload-title"
        title="Sınav Sonuçları"
        subtitle="Raporları seçin, önizlemeyi kontrol edin, sonra kaydedin. Onaylamadan hiçbir şey saklanmaz."
      />

      <SectionCard id="exam-files" title="1. Dosyaları seçin" description="En fazla 60 Excel dosyası; her dosya tek öğrenci, en çok 2 MB.">
        <FileField label="OYS öğrenci raporları (.xlsx)" accept={XLSX_ACCEPT} multiple disabled={busy} onChange={select} />
        {selection.problems.map((problem, index) => (
          <StatusMessage key={index} kind="error">
            {problem}
          </StatusMessage>
        ))}
        <p>{selection.accepted.length > 0 ? `${selection.accepted.length} dosya seçildi.` : "Henüz dosya seçilmedi."}</p>
        <Button
          onClick={() => {
            clearResults();
            preview.mutate(selection.accepted);
          }}
          loading={preview.isPending}
          disabled={selection.accepted.length === 0 || confirm.isPending}
        >
          Önizle
        </Button>
        {preview.isError && (
          <StatusMessage kind="error" onRetry={() => preview.mutate(selection.accepted)} retryDisabled={busy}>
            Önizleme alınamadı. {preview.error.message}
          </StatusMessage>
        )}
      </SectionCard>

      {preview.data && !confirm.data && (
        <SectionCard id="exam-preview" title="2. Kontrol edin ve onaylayın">
          <p role="status">
            {preview.data.ready_count} dosya kaydedilebilir, {rows.length - preview.data.ready_count} dosya atlanacak.
          </p>
          <RowList label="Önizleme">
            {rows.map((row, index) => (
              <PreviewRow
                key={index}
                row={row}
                excluded={excluded.has(index)}
                single={rows.length === 1}
                disabled={busy}
                onToggle={() => toggle(index)}
              />
            ))}
          </RowList>
          {recorded.length > 0 ? (
            <>
              <StatusMessage kind="success">
                Kaydedilecek yeni sonuç yok: {recorded.length} öğrencinin sonucu zaten kayıtlı ve sınıf analizine dahil.
              </StatusMessage>
              {actions}
            </>
          ) : (
            <Button
              icon="check"
              onClick={() => confirm.mutate(chosen)}
              loading={confirm.isPending}
              disabled={chosen.length === 0}
            >
              Onayla ve kaydet ({chosen.length})
            </Button>
          )}
          {confirm.isError && (
            <StatusMessage kind="error" onRetry={() => confirm.mutate(chosen)} retryDisabled={busy}>
              Kayıt doğrulanamadı. {confirm.error.message} Tekrar denemek güvenlidir: aynı dosya iki kez kaydedilmez.
            </StatusMessage>
          )}
        </SectionCard>
      )}

      {confirm.data && (
        <SectionCard id="exam-saved" title="Sonuç">
          <StatusMessage kind={confirm.data.saved_count > 0 ? "success" : "info"}>
            {confirm.data.saved_count} sonuç kaydedildi. Sınav sonuçları Kiko ustalık skorunu değiştirmez.
          </StatusMessage>
          {saved.length > 0 && actions}
          <RowList label="Kayıt sonucu">
            {confirm.data.rows.map((row, index) => (
              <RowItem
                key={index}
                title={row.file_name}
                tag={<Tag tone={STATUS[row.status].tone}>{STATUS[row.status].label}</Tag>}
              >
                {row.message && <p>{row.message}</p>}
              </RowItem>
            ))}
          </RowList>
        </SectionCard>
      )}

      {showAnalysis && analysed.length > 0 && <StudentAnalysis students={analysed} />}
    </div>
  );
}

function PreviewRow({
  row,
  excluded,
  single,
  disabled,
  onToggle,
}: {
  row: ExamPreviewRow;
  excluded: boolean;
  /** The only file: its chart is shown open. */
  single: boolean;
  disabled: boolean;
  onToggle: () => void;
}) {
  const status = STATUS[row.status];
  const outcomes = row.outcomes ?? [];
  // Only for students of this class, and not once the teacher takes the file out.
  const chart = row.exam && row.student_id && !excluded && outcomes.length > 0 && (
    <ExamChart
      exam={{
        exam: row.exam,
        total_points: row.total_points ?? 0,
        max_total: outcomes.reduce((sum, o) => sum + o.max_points, 0),
        outcomes,
      }}
    />
  );
  return (
    <RowItem
      title={row.full_name ?? "Ad okunamadı"}
      tag={<Tag tone={excluded ? "neutral" : status.tone}>{excluded ? "Listeden çıkarıldı" : status.label}</Tag>}
      meta={row.file_name}
    >
      {row.exam && (
        <p>
          {row.exam.course} · {row.exam.exam_name}
          {row.sitting === "mazeret" ? " (Mazeret)" : ""}
          {row.total_points != null ? ` · Toplam ${row.total_points} puan` : ""}
        </p>
      )}
      {row.message && <p>{row.message}</p>}
      {row.warnings?.map((warning) => (
        <p key={warning.code}>
          <Tag tone="warning" icon="warning">
            Uyarı
          </Tag>{" "}
          {warning.message}
        </p>
      ))}
      {chart && (single ? chart : <Disclosure summary="Sınav analizi">{chart}</Disclosure>)}
      {row.status === "ready" && (
        <Button
          variant="ghost"
          onClick={onToggle}
          disabled={disabled}
          aria-label={`${row.full_name ?? row.file_name}: ${excluded ? "geri al" : "listeden çıkar"}`}
        >
          {excluded ? "Geri al" : "Listeden çıkar"}
        </Button>
      )}
    </RowItem>
  );
}
