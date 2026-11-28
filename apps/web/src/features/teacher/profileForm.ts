/**
 * Fields a teacher fills in to describe a student (maps to StudentTwin.learning_profile).
 * Scores and mastery are NOT entered here: they only come from the student's own tasks,
 * so a person can never "type in" mastery.
 */

export const FORMAT_OPTIONS = [
  { value: "short_video", label: "Kısa video" },
  { value: "interactive_sim", label: "Etkileşimli simülasyon" },
  { value: "reading", label: "Kısa okuma" },
  { value: "practice", label: "Alıştırma" },
] as const;

export const STRENGTH_OPTIONS = [
  { value: "gorsel_yorumlama", label: "Görsel yorumlama" },
  { value: "grafik_okuma", label: "Grafik okuma" },
  { value: "problem_cozme", label: "Problem çözme" },
  { value: "dikkat_surdurme", label: "Dikkatini sürdürme" },
] as const;

export const CHALLENGE_OPTIONS = [
  { value: "degisken_kontrolu", label: "Değişken kontrolü" },
  { value: "formul_kullanimi", label: "Formül kullanımı" },
  { value: "grafik_okuma", label: "Grafik okuma" },
  { value: "dikkat_surdurme", label: "Dikkatini sürdürme" },
] as const;

export const GRADE_OPTIONS = [5, 6, 7, 8].map((g) => ({ value: String(g), label: `${g}. sınıf` }));

export const LIMITS = {
  nameMin: 2,
  nameMax: 40,
  attentionMin: 2,
  attentionMax: 20,
  maxStrengths: 3,
  maxChallenges: 3,
} as const;

export interface ProfileDraft {
  name: string;
  grade: string;
  formats: string[];
  attention: string;
  strengths: string[];
  challenges: string[];
}

export const EMPTY_DRAFT: ProfileDraft = {
  name: "",
  grade: "8",
  formats: [],
  attention: "",
  strengths: [],
  challenges: [],
};

export type ProfileErrors = Partial<Record<keyof ProfileDraft, string>>;

export interface ValidProfile {
  name: string;
  grade: number;
  learning_profile: {
    preferred_formats: string[];
    attention_span_min: number;
    strengths: string[];
    challenges: string[];
  };
}

/** Pure function: same draft, same errors. Never mutates the draft. */
export function validateProfile(draft: ProfileDraft): {
  errors: ProfileErrors;
  value: ValidProfile | null;
} {
  const errors: ProfileErrors = {};
  const name = draft.name.trim().replace(/\s+/g, " ");
  if (name.length < LIMITS.nameMin || name.length > LIMITS.nameMax) {
    errors.name = `Ad ${LIMITS.nameMin} ile ${LIMITS.nameMax} karakter arasında olmalı.`;
  }

  const grade = Number(draft.grade);
  if (!Number.isInteger(grade) || grade < 5 || grade > 8) {
    errors.grade = "Sınıf 5 ile 8 arasında olmalı.";
  }

  if (draft.formats.length === 0) {
    errors.formats = "En az bir içerik türü seçin.";
  }

  const attention = Number(draft.attention);
  if (
    draft.attention.trim() === "" ||
    !Number.isInteger(attention) ||
    attention < LIMITS.attentionMin ||
    attention > LIMITS.attentionMax
  ) {
    errors.attention = `Dikkat süresi ${LIMITS.attentionMin} ile ${LIMITS.attentionMax} dakika arasında tam sayı olmalı.`;
  }

  if (draft.strengths.length > LIMITS.maxStrengths) {
    errors.strengths = `En fazla ${LIMITS.maxStrengths} güçlü yön seçin.`;
  }
  if (draft.challenges.length > LIMITS.maxChallenges) {
    errors.challenges = `En fazla ${LIMITS.maxChallenges} zorlandığı alan seçin.`;
  }

  if (Object.keys(errors).length > 0) return { errors, value: null };

  return {
    errors,
    value: {
      name,
      grade,
      learning_profile: {
        preferred_formats: [...draft.formats],
        attention_span_min: attention,
        strengths: [...draft.strengths],
        challenges: [...draft.challenges],
      },
    },
  };
}
