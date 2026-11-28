import type { Recommendation, StudentTwin } from "../../../api/types";
import type { RecommendationsState } from "../studentTypes";
import {
  STUDENT_DIFFICULTY_LABEL,
  STUDENT_FORMAT_LABEL,
  STUDENT_SIGNAL_LABEL,
  label,
} from "../../../features/content/labels";
import { STUDENT_MAX_CARDS, isVerifiedSource, studentRecommendations } from "../../../features/content/policy";
import { Card, StatusMessage, Tag } from "../../../ui";
import { PageHeading } from "../PageHeading";
import { TactileButton } from "../TactileButton";
import "./RecommendationsPage.css";

/** Student wording: friendly, short, no scores or internal ids. */
export function StudentContentCard({ rec }: { rec: Recommendation }) {
  const { content } = rec;
  const titleId = `content-title-${content.content_id}`;
  const reasonSignal = rec.matched_signals.find((s) => s.points > 0 && s.signal !== "base");
  return (
    <li className="content-item" data-testid={`content-${content.content_id}`}>
      <Card labelledBy={titleId}>
        <h2 id={titleId} className="content-item__title">
          {content.title}
        </h2>
        <p className="content-item__meta">
          <span>{content.duration_min} dk</span>
          <span>{label(STUDENT_FORMAT_LABEL, content.format)}</span>
          <span>{label(STUDENT_DIFFICULTY_LABEL, content.difficulty)}</span>
        </p>
        <div className="content-item__why">
          <h3>Neden sana önerdik?</h3>
          {reasonSignal && (
            <p className="content-item__reason">{label(STUDENT_SIGNAL_LABEL, reasonSignal.signal)}</p>
          )}
          <p>{rec.why}</p>
        </div>
        {isVerifiedSource(content.url) ? (
          <TactileButton href={content.url} variant="secondary" icon="arrow">
            İçeriği aç: {content.title}
          </TactileButton>
        ) : (
          <p className="content-item__demo" data-testid={`demo-${content.content_id}`}>
            <Tag tone="warning" icon="warning">Demo içeriği</Tag> Bağlantı henüz doğrulanmadı, bu yüzden
            açılmıyor.
          </p>
        )}
      </Card>
    </li>
  );
}

export function RecommendationsPage({ twin, recs }: { twin: StudentTwin; recs: RecommendationsState }) {
  const span = twin.learning_profile.attention_span_min;
  const shown = studentRecommendations(recs.recommendations, span);

  return (
    <>
      <PageHeading
        id="content-title"
        eyebrow="Öğrenme çantan"
        title="Sana Önerilenler"
        subtitle={`Dikkat süren ${span} dakika, bu yüzden sana en fazla ${STUDENT_MAX_CARDS} kısa içerik seçtik.`}
      />
      {recs.isPending && <StatusMessage kind="loading">Öneriler hazırlanıyor...</StatusMessage>}
      {recs.isError && (
        <div className="recs-error" data-testid="recs-error">
          <StatusMessage kind="error">
            Öneriler şu an alınamadı. Simülasyona yine de devam edebilirsin.
          </StatusMessage>
          <TactileButton icon="refresh" onClick={recs.refetch} disabled={recs.isFetching}>
            {recs.isFetching ? "Yeniden deneniyor..." : "Tekrar dene"}
          </TactileButton>
        </div>
      )}
      {!recs.isPending && !recs.isError && shown.length === 0 && (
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
