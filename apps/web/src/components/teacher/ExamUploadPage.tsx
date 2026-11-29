import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { oyssApi } from "../../api/oyss";
import type { ExamFileStatus, ExamPreviewRow } from "../../api/types";
import { checkExamFiles, type FileSelection } from "../../features/teacher/examFiles";
import { setNewAnalysis } from "../../features/teacher/newAnalysis";
import { Button, PageHeader, SectionCard, StatusMessage, Tag, type TagTone } from "../../ui";
import { ExcelUpload } from "./ExcelUpload";
import "./TeacherPages.css";
import "./ExamUploadPage.css";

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

const NOTHING_SELECTED: FileSelection = { accepted: [], problems: [] };

export function ExamUploadPage() {
  const queryClient = useQueryClient();
  const [selection, setSelection] = useState(NOTHING_SELECTED);
  // Row positions the teacher took out; rows come back in the order the files were sent.
  const [excluded, setExcluded] = useState<ReadonlySet<number>>(new Set());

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

  function clearResults() {
    setExcluded(new Set());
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
        <ExcelUpload label="OYS öğrenci raporları (.xlsx)" disabled={busy} onSelect={select} />
        {selection.problems.length > 0 && (
          <StatusMessage kind="error">
            <ul>
              {selection.problems.map((problem, index) => (
                <li key={index}>{problem}</li>
              ))}
            </ul>
          </StatusMessage>
        )}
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
          <ul className="exam-rows">
            {rows.map((row, index) => (
              <PreviewRow
                key={index}
                row={row}
                excluded={excluded.has(index)}
                disabled={busy}
                onToggle={() => toggle(index)}
              />
            ))}
          </ul>
          <Button
            icon="check"
            onClick={() => confirm.mutate(chosen)}
            loading={confirm.isPending}
            disabled={chosen.length === 0}
          >
            Onayla ve kaydet ({chosen.length})
          </Button>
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
          {confirm.data.saved_count > 0 && <Button href="#/ogretmen/sinif">Sınıf özetini aç</Button>}
          <ul className="exam-rows">
            {confirm.data.rows.map((row, index) => (
              <li key={index} className="exam-row">
                <span className="exam-row__file">{row.file_name}</span>
                <Tag tone={STATUS[row.status].tone}>{STATUS[row.status].label}</Tag>
                {row.message && <p>{row.message}</p>}
              </li>
            ))}
          </ul>
        </SectionCard>
      )}
    </div>
  );
}

function PreviewRow({
  row,
  excluded,
  disabled,
  onToggle,
}: {
  row: ExamPreviewRow;
  excluded: boolean;
  disabled: boolean;
  onToggle: () => void;
}) {
  const status = STATUS[row.status];
  return (
    <li className="exam-row">
      <strong>{row.full_name ?? "Ad okunamadı"}</strong>
      <Tag tone={excluded ? "neutral" : status.tone}>{excluded ? "Listeden çıkarıldı" : status.label}</Tag>
      <span className="exam-row__file">{row.file_name}</span>
      {row.exam && (
        <p>
          {row.exam.course} · {row.exam.exam_name}
          {row.sitting === "mazeret" ? " (Mazeret)" : ""}
          {row.total_points != null ? ` · Toplam ${row.total_points} puan` : ""}
        </p>
      )}
      {row.message && <p>{row.message}</p>}
      {row.warnings?.map((warning) => (
        <p key={warning.code} className="exam-row__warning">
          Uyarı: {warning.message}
        </p>
      ))}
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
    </li>
  );
}
