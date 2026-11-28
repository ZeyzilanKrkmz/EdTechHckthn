import { useState } from "react";
import type { StudentTwin } from "../../api/types";
import { CHALLENGE_OPTIONS, FORMAT_OPTIONS, STRENGTH_OPTIONS, type ValidProfile } from "../../features/teacher/profileForm";
import { Card, PageHeader, PreviewCard, StatusMessage, Tag } from "../../ui";
import { StudentProfileForm } from "./StudentProfileForm";
import "./TeacherPages.css";

function labelOf(options: readonly { value: string; label: string }[], value: string): string {
  return options.find((o) => o.value === value)?.label ?? value;
}

function TagList({ values, options }: { values: readonly string[]; options: readonly { value: string; label: string }[] }) {
  if (values.length === 0) return <span>Belirtilmedi</span>;
  return (
    <ul className="tag-row">
      {values.map((v) => (
        <li key={v}>
          <Tag>{labelOf(options, v)}</Tag>
        </li>
      ))}
    </ul>
  );
}

function ProfileFacts({
  grade,
  profile,
}: {
  grade: number;
  profile: ValidProfile["learning_profile"];
}) {
  return (
    <dl className="facts">
      <div>
        <dt>Sınıf</dt>
        <dd>{grade}. sınıf</dd>
      </div>
      <div>
        <dt>Dikkat süresi</dt>
        <dd>{profile.attention_span_min} dakika</dd>
      </div>
      <div>
        <dt>Tercih ettiği içerik türleri</dt>
        <dd>
          <TagList values={profile.preferred_formats} options={FORMAT_OPTIONS} />
        </dd>
      </div>
      <div>
        <dt>Güçlü yönleri</dt>
        <dd>
          <TagList values={profile.strengths} options={STRENGTH_OPTIONS} />
        </dd>
      </div>
      <div>
        <dt>Zorlandığı alanlar</dt>
        <dd>
          <TagList values={profile.challenges} options={CHALLENGE_OPTIONS} />
        </dd>
      </div>
    </dl>
  );
}

export function StudentProfilesPage({ twin }: { twin: StudentTwin | undefined }) {
  const [draft, setDraft] = useState<ValidProfile | null>(null);

  return (
    <div className="stack">
      <PageHeader
        id="profiles-title"
        eyebrow="Öğrenci verileri"
        title="Öğrenci Profilleri"
        subtitle="Öğrencinin öğrenme tercihlerini buradan girersiniz. Skorlar öğrencinin kendi görevlerinden gelir, elle girilmez."
      />

      {twin && (
        <Card labelledBy="current-profile">
          <h2 id="current-profile">
            {twin.name} · mevcut profil
          </h2>
          <ProfileFacts grade={twin.grade} profile={twin.learning_profile} />
        </Card>
      )}

      <PreviewCard title="Yeni öğrenci profili" headingId="new-profile">
        <p>
          Formu doldurup taslağı kontrol edebilirsiniz. Kaydetme, öğrenci oluşturma servisi hazır
          olunca açılacak.
        </p>
        <StudentProfileForm onDraft={setDraft} />
      </PreviewCard>

      {draft && (
        <Card tone="success" labelledBy="draft-title" testId="profile-draft">
          <h2 id="draft-title">Taslak hazır: {draft.name}</h2>
          <ProfileFacts grade={draft.grade} profile={draft.learning_profile} />
          <StatusMessage kind="info">
            Bu taslak henüz kaydedilmedi. Kayıt için backend kontratı bekleniyor.
          </StatusMessage>
        </Card>
      )}
    </div>
  );
}
