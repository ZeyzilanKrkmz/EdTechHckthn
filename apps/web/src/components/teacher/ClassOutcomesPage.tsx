import { useEffect, useState } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { ApiError } from "../../api/client";
import { oyssApi } from "../../api/oyss";
import type { ClassOutcomeStat } from "../../api/types";
import { TOPIC_LABEL } from "../../features/teacher/evidence";
import { hasNewAnalysis, setNewAnalysis } from "../../features/teacher/newAnalysis";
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
      eyebrow="8-A · OYS sonuçları"
      title="Sınav Kazanımları"
      subtitle="Yüklenen sınav raporlarından hesaplanır; Kiko ustalık skorlarından ayrıdır."
    />
  );

  if (error instanceof ApiError && error.status === 404) {
    return (
      <div className="stack">
        {header}
        <EmptyState
          icon="doc"
          title="Henüz sınav sonucu yok"
          description="Sınıf özeti, OYS raporları yüklenip onaylandıktan sonra görünür."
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

  const top = data.top_struggles[0];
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

      <SectionCard id="top-struggle" title="En çok zorlanılan kazanım" tone="accent">
        {top ? (
          <Outcome stat={top} />
        ) : (
          <p>Bu eşikte öne çıkan kazanım yok: ya eşik altında öğrenci yok ya da veri 5 öğrenciden az.</p>
        )}
      </SectionCard>

      <SectionCard id="all-outcomes" title="Tüm kazanımlar" description="En zayıftan güçlüye sıralıdır.">
        <ol className="exam-rows">
          {data.outcomes.map((stat) => (
            <li key={stat.outcome} className="exam-row">
              <Outcome stat={stat} />
            </li>
          ))}
        </ol>
      </SectionCard>

      <p>{data.disclaimer}</p>
    </div>
  );
}

function Outcome({ stat }: { stat: ClassOutcomeStat }) {
  return (
    <div className="outcome">
      {stat.outcome.length > SHORT_TEXT ? (
        <details>
          <summary>{stat.outcome.slice(0, SHORT_TEXT).trimEnd()}…</summary>
          <p>{stat.outcome}</p>
        </details>
      ) : (
        <p>
          <strong>{stat.outcome}</strong>
        </p>
      )}
      <div className="outcome__tags">
        {stat.topic && <Tag>{TOPIC_LABEL[stat.topic] ?? stat.topic}</Tag>}
        {stat.low_data && <Tag tone="warning">Veri az</Tag>}
        <Tag tone={stat.action === "none" ? "neutral" : "info"}>{ACTION[stat.action]}</Tag>
      </div>
      <p>{stat.reason}</p>
    </div>
  );
}
