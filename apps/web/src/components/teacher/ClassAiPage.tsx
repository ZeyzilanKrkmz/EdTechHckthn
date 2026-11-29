// Yalnız mevcut tasarım sistemi: PageHeader, AiNotice, MetricStrip, SectionCard, Tag,
// StatusMessage, Button. Yeni renk/yazı yok; yeni sınıflar ClassAi.css'te, TeacherPages.css
// token'larını kullanır.
//
// İlkeler (K-021): her oranda pay/payda; "örnek veri" etiketi; model sayı üretmez (sayılar
// analizden); tek oturum ustalık değildir; kanıt ve sınav ayrı kaynak.
import type { ClassOverview, GroupKey } from "../../api/types";
import { useClassOverview } from "../../features/teacher/classAi";
import { MetricStrip, PageHeader, SectionCard, StatusMessage, Tag, type TagTone } from "../../ui";
import { AiNotice } from "./AiNotice";
import { AssistantPanel } from "./AssistantPanel";
import "./ClassAi.css";
import "./TeacherPages.css";

const GROUP_TONE: Record<GroupKey, TagTone> = {
  independent: "success",
  supported: "info",
  not_resolved: "warning",
  no_evidence: "neutral",
};

function share(count: number, total: number): string {
  return `${count}/${total}`;
}

function nameOf(names: Record<string, string>, id: string): string {
  return names[id] ?? id;
}

export function ClassAiPage({ names }: { names: Record<string, string> }) {
  const { data, isPending, isError, refetch, isFetching } = useClassOverview();

  if (isPending) return <StatusMessage kind="loading">Sınıf analizi yükleniyor...</StatusMessage>;
  if (isError)
    return (
      <StatusMessage kind="error" onRetry={() => refetch()} retryDisabled={isFetching}>
        Sınıf analizi alınamadı.
      </StatusMessage>
    );
  return <ClassAiView data={data} names={names} />;
}

export function ClassAiView({
  data,
  names,
}: {
  data: ClassOverview;
  names: Record<string, string>;
}) {
  const misconception = data.misconceptions[0];
  return (
    <div className="stack">
      <PageHeader
        id="class-ai-title"
        eyebrow={`${data.class_name} · Sınıf durumu`}
        title="Sınıf Analizi"
        subtitle="Kiko görevlerinden gelen kanıtlar sınıf düzeyinde. Sayılar kanıtlardan hesaplanır; yorum ve karar sizin."
      />
      {data.is_sample && (
        <div className="class-ai__sample">
          <Tag tone="info" icon="info" testId="sample-badge">
            Örnek veri
          </Tag>
          <span>Bu sınıfın Ece dışındaki öğrencileri sentetiktir.</span>
        </div>
      )}
      <AiNotice />
      <MetricStrip
        label="Sınıf özeti"
        items={[
          { label: "Öğrenci", value: data.students },
          {
            label: "Kanıtı olan",
            value: share(data.with_evidence.count, data.with_evidence.total),
            testId: "with-evidence",
          },
          {
            label: "Kap şekli yanılgısı süren",
            value: misconception ? share(misconception.share.count, misconception.share.total) : "0",
          },
          { label: "İnceleme bekleyen", value: data.review_queue.length },
        ]}
      />

      <SectionCard
        id="class-ai-groups"
        title="Gruplar"
        description="Her öğrenci son kanıtına göre tek bir gruptadır."
      >
        <ul className="list-reset class-ai__groups">
          {data.groups.map((g) => (
            <li key={g.key} className="class-ai__group" data-testid={`group-${g.key}`}>
              <div className="class-ai__group-head">
                <Tag tone={GROUP_TONE[g.key]}>{g.label}</Tag>
                <strong>{share(g.student_ids.length, data.students)}</strong>
              </div>
              <p className="class-ai__names">
                {g.student_ids.length
                  ? g.student_ids.map((id) => nameOf(names, id)).join(", ")
                  : "Yok"}
              </p>
            </li>
          ))}
        </ul>
      </SectionCard>

      <SectionCard
        id="class-ai-stages"
        title="Aşama zorluğu"
        description="Görevin hangi aşamasında Kiko'dan destek alındı."
      >
        <ul className="list-reset class-ai__stages">
          {data.stages.map((s) => (
            <li key={s.stage} data-testid={`stage-${s.stage}`}>
              <span>{s.label}</span>
              <strong>
                {share(s.supported.count, s.supported.total)} öğrenci destek aldı
              </strong>
            </li>
          ))}
        </ul>
      </SectionCard>

      <SectionCard
        id="class-ai-next"
        title="Yarınki ders için öneriler"
        description="Kural tabanlı; en fazla üç öneri, sayılar hesaptan."
        tone="teal"
      >
        <ol className="class-ai__next">
          {data.next_steps.map((n) => (
            <li key={n.basis}>{n.text}</li>
          ))}
        </ol>
      </SectionCard>

      <AssistantPanel classId={data.class_id} isSample={data.is_sample} />
    </div>
  );
}
