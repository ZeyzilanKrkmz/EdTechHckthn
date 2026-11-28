import type { Recommendation, StudentTwin } from "../../api/types";
import {
  STUDENT_DIFFICULTY_LABEL,
  STUDENT_FORMAT_LABEL,
  STUDENT_SIGNAL_LABEL,
  label,
} from "../../features/content/labels";
import { STUDENT_MAX_CARDS, studentRecommendations } from "../../features/content/policy";
import { useRecommendations } from "../../features/content/useRecommendations";
import { Button, Card, PageHeader, StatusMessage, Tag } from "../../ui";
import "./ContentCards.css";

/** Student wording: friendly, short, no scores or internal ids. */
export function StudentContentCard({ rec }: { rec: Recommendation }) {
  const { content } = rec;
  const titleId = `content-title-${content.content_id}`;
  return (
    <li className="content-item" data-testid={`content-${content.content_id}`}>
      <Card labelledBy={titleId}>
        <h2 id={titleId} className="content-item__title">
          {content.title}
        </h2>
        <p className="content-item__meta">
          <Tag tone="warning" icon="star">
            Destekli görev
          </Tag>
          <Tag icon="clock">{content.duration_min} dk</Tag>
          <Tag icon="play">{label(STUDENT_FORMAT_LABEL, content.format)}</Tag>
          <Tag>{label(STUDENT_DIFFICULTY_LABEL, content.difficulty)}</Tag>
        </p>
        <div className="content-item__why">
          <h3>Neden sana önerdik?</h3>
          <p>{rec.why}</p>
        </div>
        <ul className="content-item__signals" aria-label="Sana uyan yönleri">
          {rec.matched_signals.map((s) => (
            <li key={s}>
              <Tag tone="success" icon="check">
                {label(STUDENT_SIGNAL_LABEL, s)}
              </Tag>
            </li>
          ))}
        </ul>
        <Button href={content.url} icon="arrow">
          İçeriği aç: {content.title}
        </Button>
      </Card>
    </li>
  );
}

export function RecommendedContent({ twin }: { twin: StudentTwin }) {
  const { data, isPending, isError, refetch, isFetching } = useRecommendations(
    twin.student_id,
    "sivi_basinci",
  );
  const span = twin.learning_profile.attention_span_min;
  const shown = data ? studentRecommendations(data.recommendations, span) : [];

  return (
    <>
      <PageHeader
        id="content-title"
        eyebrow="Öğrenme çantan"
        title="Sana Önerilenler"
        subtitle={`Dikkat süren ${span} dakika, bu yüzden sana en fazla ${STUDENT_MAX_CARDS} kısa içerik seçtik.`}
      />
      {isPending && <StatusMessage kind="loading">Öneriler hazırlanıyor...</StatusMessage>}
      {isError && (
        <StatusMessage kind="error" onRetry={() => refetch()} retryDisabled={isFetching}>
          Öneriler şu an alınamadı. Simülasyona yine de devam edebilirsin.
        </StatusMessage>
      )}
      {data && shown.length === 0 && (
        <StatusMessage kind="empty">Şu an için sana uygun içerik yok.</StatusMessage>
      )}
      {shown.length > 0 && (
        <ul className="content-list">
          {shown.map((r) => (
            <StudentContentCard key={r.content.content_id} rec={r} />
          ))}
        </ul>
      )}
    </>
  );
}
