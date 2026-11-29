import { useEffect, useState } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { ApiError } from "../../api/client";
import { oyssApi } from "../../api/oyss";
import type { ClassOutcomeStat } from "../../api/types";
import { TOPIC_LABEL } from "../../features/teacher/evidence";
import { hasNewAnalysis, setNewAnalysis } from "../../features/teacher/newAnalysis";
import {
  Button,
  Disclosure,
  EmptyState,
  LoadingSkeleton,
  MetricStrip,
  PageHeader,
  RowItem,
  RowList,
  SectionCard,
  SelectField,
  StatusMessage,
  Tag,
  TagList,
} from "../../ui";
import { CLASS_ID } from "./ExamUploadPage";
import { KikoIdeas } from "./KikoIdeas";
import "./TeacherPages.css";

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
      title="Sınıfın Genel Durumu"
      subtitle="8-A sınıfı. Onaylanan sınav sonuçlarından hesaplanır; Kiko ustalık skorlarından ayrıdır."
    />
  );

  if (error instanceof ApiError && error.status === 404) {
    return (
      <div className="stack">
        {header}
        <EmptyState
          icon="doc"
          headingLevel={2}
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
      <MetricStrip
        label="Sınav özeti"
        items={[
          { label: "Sınav", value: `${data.exam.course} · ${data.exam.exam_name}` },
          { label: "Kapsam", value: data.coverage_text },
        ]}
      />
      <SelectField
        label="Başarı eşiği"
        value={String(threshold)}
        onChange={(value) => setThreshold(Number(value))}
        options={THRESHOLDS.map((t) => ({ value: String(t), label: `%${t}` }))}
      />
      {isFetching && <StatusMessage kind="loading">Güncelleniyor…</StatusMessage>}

      <SectionCard
        id="attention"
        title="Üzerinde durulması gereken konular"
        description="En zayıftan güçlüye. Öneriler kural tabanlıdır; karar öğretmenindir."
        tone="accent"
      >
        {attention.length === 0 ? (
          <StatusMessage kind="empty">Bu eşikte eşik altında kalan öğrenci yok.</StatusMessage>
        ) : (
          <RowList label="Üzerinde durulması gereken konular">
            {attention.map((stat) => (
              <Outcome key={stat.outcome} stat={stat} isTop={stat.outcome === top} />
            ))}
          </RowList>
        )}
      </SectionCard>

      {fine.length > 0 && (
        <SectionCard id="fine" title="Eşik altında öğrenci olmayan kazanımlar">
          <RowList label="Eşik altında öğrenci olmayan kazanımlar">
            {fine.map((stat) => (
              <RowItem
                key={stat.outcome}
                title={stat.outcome}
                meta={`${stat.students_with_data} öğrenci · ortalama ${percent(stat.average_ratio)}`}
              />
            ))}
          </RowList>
        </SectionCard>
      )}

      <StatusMessage kind="info">{data.disclaimer}</StatusMessage>
    </div>
  );
}

const percent = (ratio: number) => `%${Math.round(ratio * 100)}`;

function Outcome({ stat, isTop }: { stat: ClassOutcomeStat; isTop: boolean }) {
  const topic = stat.topic ? (TOPIC_LABEL[stat.topic] ?? stat.topic) : null;
  return (
    <RowItem
      title={topic ?? "Diğer kazanım"}
      tag={
        <TagList>
          {isTop && (
            <Tag tone="warning" icon="warning">
              En çok zorlanılan
            </Tag>
          )}
          {stat.low_data && <Tag tone="warning">Veri az</Tag>}
          <Tag tone="info">{ACTION[stat.action]}</Tag>
        </TagList>
      }
    >
      <p>
        <strong>
          {stat.students_with_data} öğrencinin {stat.below_threshold} tanesi eşiğin altında
        </strong>{" "}
        · ortalama {percent(stat.average_ratio)} · {stat.question_count} soruya dayanıyor
      </p>
      {stat.outcome.length > SHORT_TEXT ? (
        <Disclosure summary={`${stat.outcome.slice(0, SHORT_TEXT).trimEnd()}…`}>{stat.outcome}</Disclosure>
      ) : (
        <p>{stat.outcome}</p>
      )}
      <KikoIdeas stat={stat} />
    </RowItem>
  );
}
