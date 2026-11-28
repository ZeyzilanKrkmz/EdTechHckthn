import { useState, type FormEvent } from "react";
import {
  CHALLENGE_OPTIONS,
  EMPTY_DRAFT,
  FORMAT_OPTIONS,
  GRADE_OPTIONS,
  LIMITS,
  STRENGTH_OPTIONS,
  validateProfile,
  type ProfileDraft,
  type ProfileErrors,
  type ValidProfile,
} from "../../features/teacher/profileForm";
import { Button, ChipGroup, NumberField, SelectField, TextField } from "../../ui";
import "./TeacherPages.css";

/**
 * Teacher-side data entry for a student's learning profile.
 * It only validates and returns a draft: there is no save endpoint in the locked contract yet.
 */
export function StudentProfileForm({ onDraft }: { onDraft: (draft: ValidProfile | null) => void }) {
  const [draft, setDraft] = useState<ProfileDraft>(EMPTY_DRAFT);
  const [errors, setErrors] = useState<ProfileErrors>({});

  const set = <K extends keyof ProfileDraft>(key: K, value: ProfileDraft[K]) =>
    setDraft((d) => ({ ...d, [key]: value }));

  const submit = (e: FormEvent) => {
    e.preventDefault();
    const result = validateProfile(draft);
    setErrors(result.errors);
    onDraft(result.value);
  };

  const reset = () => {
    setDraft(EMPTY_DRAFT);
    setErrors({});
    onDraft(null);
  };

  return (
    <form className="stack" onSubmit={submit} noValidate aria-label="Yeni öğrenci profili">
      <section className="form-section" aria-labelledby="profile-basics">
        <h3 id="profile-basics">Temel bilgiler</h3>
        <div className="profile-grid">
          <TextField
            label="Öğrencinin adı"
            value={draft.name}
            onChange={(v) => set("name", v)}
            maxLength={LIMITS.nameMax}
            error={errors.name}
          />
          <SelectField
            label="Sınıf"
            value={draft.grade}
            onChange={(v) => set("grade", v)}
            options={GRADE_OPTIONS}
            error={errors.grade}
          />
          <NumberField
            label="Dikkat süresi"
            unit="dakika"
            value={draft.attention}
            onChange={(v) => set("attention", v)}
            min={LIMITS.attentionMin}
            max={LIMITS.attentionMax}
            hint="Öğrenciye gösterilecek içeriklerin üst süre sınırı olur."
            error={errors.attention}
          />
        </div>
      </section>
      <section className="form-section" aria-labelledby="profile-preferences">
        <h3 id="profile-preferences">Öğrenme tercihleri</h3>
        <ChipGroup
          legend="Tercih ettiği içerik türleri"
          hint="En az bir tür seçin."
          options={FORMAT_OPTIONS}
          selected={draft.formats}
          onChange={(v) => set("formats", v)}
          error={errors.formats}
        />
      </section>
      <section className="form-section" aria-labelledby="profile-observations">
        <h3 id="profile-observations">Öğretmen gözlemleri</h3>
        <div className="profile-observations">
          <ChipGroup
            legend="Güçlü yönleri"
            hint={`En fazla ${LIMITS.maxStrengths} seçim.`}
            options={STRENGTH_OPTIONS}
            selected={draft.strengths}
            onChange={(v) => set("strengths", v)}
            error={errors.strengths}
          />
          <ChipGroup
            legend="Zorlandığı alanlar"
            hint={`En fazla ${LIMITS.maxChallenges} seçim.`}
            options={CHALLENGE_OPTIONS}
            selected={draft.challenges}
            onChange={(v) => set("challenges", v)}
            error={errors.challenges}
          />
        </div>
      </section>
      <div className="profile-actions">
        <Button type="submit" icon="check">
          Taslağı kontrol et
        </Button>
        <Button type="button" variant="ghost" icon="refresh" onClick={reset}>
          Formu temizle
        </Button>
      </div>
    </form>
  );
}
