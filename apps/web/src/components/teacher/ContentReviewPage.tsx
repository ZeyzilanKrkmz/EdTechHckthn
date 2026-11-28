import type { Recommendation, StudentTwin } from "../../api/types";
import {
  DIFFICULTY_LABEL,
  FORMAT_LABEL,
  SIGNAL_LABEL,
  label,
} from "../../features/content/labels";
import {
  STUDENT_MAX_CARDS,
  hostOf,
  studentRecommendations,
  teacherChecks,
} from "../../features/content/policy";
import { useRecommendations } from "../../features/content/useRecommendations";
import { MISCONCEPTION_LABEL } from "../../features/teacher/evidence";
import { Button, Card, Icon, PageHeader, Stat, StatusMessage, Tag } from "../../ui";
import "./TeacherPages.css";

/** Teacher wording: complete metadata, the system's reasoning and the checks behind each item. */
function ContentReviewCard({
  rec,
  twin,
  visibleToStudent,
}: {
  rec: Recommendation;
  twin: StudentTwin;
  visibleToStudent: boolean;
}) {
  const { content } = rec;
  const titleId = `review-${content.content_id}`;
  const checks = teacherChecks(
    rec,
    twin.learning_profile.attention_span_min,
    twin.topic_mastery.sivi_basinci.active_misconceptions,
  );
  return (
    <li data-testid={`review-${content.content_id}`} data-visible={visibleToStudent}>
      <Card labelledBy={titleId}>
        <div className="row-head">
          <h3 id={titleId}>{content.title}</h3>
          <Tag tone={visibleToStudent ? "success" : "warning"} icon={visibleToStudent ? "check" : "lock"}>
            {visibleToStudent ? "Öğrenciye gösterilir" : "Öğrenciden gizlenir"}
          </Tag>
        </div>
        <dl className="facts">
          <div>
            <dt>İçerik kimliği</dt>
            <dd>{content.content_id}</dd>
          </div>
          <div>
            <dt>Kaynak platform</dt>
            <dd>{content.source_platform}</dd>
          </div>
          <div>
            <dt>Bağlantı</dt>
            <dd>{hostOf(content.url)}</dd>
          </div>
          <div>
            <dt>Format · süre · zorluk</dt>
            <dd>
              {label(FORMAT_LABEL, content.format)} · {content.duration_min} dk ·{" "}
              {label(DIFFICULTY_LABEL, content.difficulty)}
            </dd>
          </div>
          <div>
            <dt>Hedeflenen yanılgı</dt>
            <dd>{label(MISCONCEPTION_LABEL, content.target_misconception)}</dd>
          </div>
          <div>
            <dt>Sistem skoru</dt>
            <dd>{rec.score}/100</dd>
          </div>
        </dl>
        <p>
          <strong>Sistem gerekçesi:</strong> {rec.why}
        </p>
        <ul className="tag-row" aria-label="Eşleşme sinyalleri">
          {rec.matched_signals.map((s) => (
            <li key={s}>
              <Tag icon="check">{label(SIGNAL_LABEL, s)}</Tag>
            </li>
          ))}
        </ul>
        <ul className="checks" aria-label="Kontroller">
          {checks.map((c) => (
            <li key={c.id} className={`check ${c.ok ? "" : "check--bad"}`} data-ok={c.ok}>
              <Icon name={c.ok ? "check" : "warning"} />
              <span>
                {c.label}: {c.detail}
              </span>
            </li>
          ))}
        </ul>
        <p className="row-actions">
          <Button href={content.url} variant="ghost" icon="arrow">
            Kaynağı aç: {content.title}
          </Button>
        </p>
      </Card>
    </li>
  );
}

export function ContentReviewPage({ twin }: { twin: StudentTwin | undefined }) {
  const { data, isPending, isError, refetch, isFetching } = useRecommendations(
    twin?.student_id ?? "",
    "sivi_basinci",
  );
  const span = twin?.learning_profile.attention_span_min ?? 0;
  const all = data?.recommendations ?? [];
  const visibleIds = new Set(studentRecommendations(all, span).map((r) => r.content.content_id));

  return (
    <div className="stack">
      <PageHeader
        id="content-review-title"
        eyebrow="İçerik kontrolü"
        title="İçerik Önerileri"
        subtitle="Sistemin Ece için seçtiği içerikler, kaynak bilgileri ve öğrenciye neden gösterildiği ya da gösterilmediği."
      />
      <Card tone="sunk" labelledBy="rules-title">
        <h2 id="rules-title">Öğrenci ekranı kuralları</h2>
        <ul className="checks">
          <li className="check">
            <Icon name="clock" />
            <span>Yalnızca öğrencinin dikkat süresine ({span} dk) sığan içerikler gösterilir.</span>
          </li>
          <li className="check">
            <Icon name="star" />
            <span>En fazla {STUDENT_MAX_CARDS} içerik, sistem skoruna göre sıralı gösterilir.</span>
          </li>
          <li className="check">
            <Icon name="shield" />
            <span>Öğrenci; skor, içerik kimliği ve kaynak ayrıntılarını görmez, yalnızca kısa gerekçeyi görür.</span>
          </li>
        </ul>
      </Card>
      {isPending && twin && <StatusMessage kind="loading">İçerikler yükleniyor...</StatusMessage>}
      {isError && (
        <StatusMessage kind="error" onRetry={() => refetch()} retryDisabled={isFetching}>
          İçerik önerileri alınamadı.
        </StatusMessage>
      )}
      {data && (
        <>
          <div className="grid" aria-label="Özet">
            <Stat label="Sistemin önerdiği" value={all.length} />
            <Stat label="Öğrenciye gösterilen" value={visibleIds.size} />
            <Stat label="Kurallar nedeniyle gizlenen" value={all.length - visibleIds.size} />
          </div>
          {twin && (
            <ul className="list-reset stack">
              {all.map((r) => (
                <ContentReviewCard
                  key={r.content.content_id}
                  rec={r}
                  twin={twin}
                  visibleToStudent={visibleIds.has(r.content.content_id)}
                />
              ))}
            </ul>
          )}
        </>
      )}
    </div>
  );
}
