import { useEffect, useState } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { ApiError } from "../../api/client";
import { oyssApi } from "../../api/oyss";
import type { ClassOutcomeStat } from "../../api/types";
import { TOPIC_LABEL } from "../../features/teacher/evidence";
import { hasNewAnalysis, setNewAnalysis } from "../../features/teacher/newAnalysis";
import { suggestionsFor } from "../../features/teacher/suggestions";
import {
  Button,
  EmptyState,
  LoadingSkeleton,
  PageHeader,
  SectionCard,
  SelectField,
  StatusMessage,
  Tag,
} from "../../ui";
import { CLASS_ID } from "./ExamUploadPage";
import "./TeacherPages.css";
import "./ExamUploadPage.css";

const THRESHOLDS = [40, 50, 60, 70, 80];
/** The server's default; sent explicitly so the picker and the summary always agree. */
const DEFAULT_THRESHOLD = 50;
const SHORT_TEXT = 90;

const ACTION = {
  class_review: "Sınıfla tekrar öner",
  targeted_practice: "Bu öğrencilere çalışma öner",
  none: "Öneri yok",
} as const;

export function ClassOutcomesPage() {
  const [threshold, setThreshold] = useState(DEFAULT_THRESHOLD);
  const [isNew] = useState(hasNewAnalysis);
  const { data, error, isPending, isFetching, refetch } = useQuery({
    queryKey: ["class-outcomes", CLASS_ID, threshold],
    queryFn: () => oyssApi.classOutcomes(CLASS_ID, threshold),
    placeholderData: keepPreviousData,
    retry: false,
  });
  const loaded = data !== undefined;

  useEffect(() => {
    if (loaded) setNewAnalysis(false);
  }, [loaded]);

  const header = (
    <PageHeader
      id="class-outcomes-title"
      eyebrow="8-A · Sınav kazanımları"
      title="Sınıfın Genel Durumu"
      subtitle="Onaylanan sınav sonuçlarından hesaplanır; Kiko ustalık skorlarından ayrıdır."
    />
  );

  if (error instanceof ApiError && error.status === 404) {
    return (
      <div className="stack">
        {header}
        <EmptyState
          icon="doc"
          title="Henüz sınav sonucu yok"
          description="Sınav sonuçları onaylandıktan sonra sınıfın konu bazında durumu ve öneriler burada görünür."
          action={<Button href="#/ogretmen/sinavlar">Sınav raporu yükle</Button>}
        />
      </div>
    );
  }
  if (error) {
    return (
      <div className="stack">
        {header}
        <StatusMessage kind="error" onRetry={() => refetch()} retryDisabled={isFetching}>
          Sınıf özeti alınamadı. {error.message}
        </StatusMessage>
      </div>
    );
  }
  if (isPending) {
    return (
      <div className="stack">
        {header}
        <LoadingSkeleton label="Sınıf özeti yükleniyor" />
      </div>
    );
  }

  const top = data.top_struggles[0]?.outcome;
  const attention = data.outcomes.filter((stat) => stat.below_threshold > 0);
  const fine = data.outcomes.filter((stat) => stat.below_threshold === 0);
  return (
    <div className="stack">
      {header}
      {isNew && <Tag tone="brand" icon="info">Yeni analiz</Tag>}
      <p>
        <strong>
          {data.exam.course} · {data.exam.exam_name}
        </strong>
        <br />
        {data.coverage_text}
      </p>
      <SelectField
        label="Başarı eşiği"
        value={String(threshold)}
        onChange={(value) => setThreshold(Number(value))}
        options={THRESHOLDS.map((t) => ({ value: String(t), label: `%${t}` }))}
      />
      <div aria-live="polite">{isFetching && <p>Güncelleniyor…</p>}</div>

      <SectionCard
        id="attention"
        title="Üzerinde durulması gereken konular"
        description="En zayıftan güçlüye. Öneriler kural tabanlıdır; karar öğretmenindir."
        tone="accent"
      >
        {attention.length === 0 ? (
          <p>Bu eşikte eşik altında kalan öğrenci yok.</p>
        ) : (
          <ol className="exam-rows">
            {attention.map((stat) => (
              <li key={stat.outcome} className="exam-row">
                <Outcome stat={stat} isTop={stat.outcome === top} />
              </li>
            ))}
          </ol>
        )}
      </SectionCard>

      {fine.length > 0 && (
        <SectionCard id="fine" title="Eşik altında öğrenci olmayan kazanımlar">
          <ul className="exam-rows">
            {fine.map((stat) => (
              <li key={stat.outcome} className="exam-row">
                <p>{stat.outcome}</p>
                <p>
                  {stat.students_with_data} öğrenci · ortalama {percent(stat.average_ratio)}
                </p>
              </li>
            ))}
          </ul>
        </SectionCard>
      )}

      <p>{data.disclaimer}</p>
    </div>
  );
}

const percent = (ratio: number) => `%${Math.round(ratio * 100)}`;

function Outcome({ stat, isTop }: { stat: ClassOutcomeStat; isTop: boolean }) {
  const topic = stat.topic ? (TOPIC_LABEL[stat.topic] ?? stat.topic) : null;
  return (
    <div className="outcome">
      <div className="outcome__tags">
        {isTop && <Tag tone="warning" icon="warning">En çok zorlanılan</Tag>}
        {stat.low_data && <Tag tone="warning">Veri az</Tag>}
        <Tag tone="info">{ACTION[stat.action]}</Tag>
      </div>
      <h3>{topic ?? "Diğer kazanım"}</h3>
      <p>
        <strong>
          {stat.students_with_data} öğrencinin {stat.below_threshold} tanesi eşiğin altında
        </strong>{" "}
        · ortalama {percent(stat.average_ratio)} · {stat.question_count} soruya dayanıyor
      </p>
      {stat.outcome.length > SHORT_TEXT ? (
        <details>
          <summary>{stat.outcome.slice(0, SHORT_TEXT).trimEnd()}…</summary>
          <p>{stat.outcome}</p>
        </details>
      ) : (
        <p>{stat.outcome}</p>
      )}
      <ul>
        {suggestionsFor(stat).map((text) => (
          <li key={text}>{text}</li>
        ))}
      </ul>
    </div>
  );
}
