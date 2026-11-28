import type { Recommendation } from "../../api/types";
import { Icon } from "../Icon";
import { DIFFICULTY_LABEL, FORMAT_LABEL, SIGNAL_LABEL, label } from "../../features/content/labels";
import { useRecommendations } from "../../features/content/useRecommendations";
import "./ContentCards.css";

export function RecommendationCard({ rec }: { rec: Recommendation }) {
  const { content } = rec;
  return (
    <li className="content-card" data-testid={`content-${content.content_id}`}>
      <h3 className="content-card__title">{content.title}</h3>
      <p className="content-card__meta">
        <span className="tag tag--assisted">Destekli görev</span>
        <span>{content.duration_min} dk</span>
        <span>{label(FORMAT_LABEL, content.format)}</span>
        <span>{label(DIFFICULTY_LABEL, content.difficulty)}</span>
        <span>Kaynak: {content.source_platform}</span>
      </p>
      <div className="content-card__why">
        <h4>Neden bu içerik?</h4>
        <p>{rec.why}</p>
      </div>
      <ul className="chips" aria-label="Eşleşme sinyalleri">
        {rec.matched_signals.map((s) => (
          <li key={s} className="chip">
            <Icon name="check" /> {label(SIGNAL_LABEL, s)}
          </li>
        ))}
      </ul>
      <a className="btn btn--link" href={content.url} target="_blank" rel="noopener noreferrer">
        İçeriği aç<span className="sr-only"> (yeni sekmede açılır): {content.title}</span>
      </a>
    </li>
  );
}

export function ContentCards({ studentId, topic }: { studentId: string; topic: string }) {
  const { data, isPending, isError, refetch, isFetching } = useRecommendations(studentId, topic);

  return (
    <section aria-labelledby="content-title">
      <h2 id="content-title">Sana önerilenler</h2>
      {isPending && <p className="status" role="status">Öneriler hazırlanıyor...</p>}
      {isError && (
        <div className="status status--error" role="alert">
          <p>Öneriler şu an alınamadı. Simülasyona yine de devam edebilirsin.</p>
          <button className="btn" onClick={() => refetch()} disabled={isFetching}>
            Tekrar dene
          </button>
        </div>
      )}
      {data && data.recommendations.length === 0 && (
        <p className="status">Şu an için önerilen içerik yok.</p>
      )}
      {data && data.recommendations.length > 0 && (
        <ul className="content-list">
          {data.recommendations.map((r) => (
            <RecommendationCard key={r.content.content_id} rec={r} />
          ))}
        </ul>
      )}
    </section>
  );
}
