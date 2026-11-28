/**
 * Same content, two audiences, two vocabularies.
 * Student wording is short and friendly; teacher wording is precise and shows the system's reasoning.
 */

// ---- student wording ----
export const STUDENT_SIGNAL_LABEL: Record<string, string> = {
  base: "Konuna uygun",
  misconception_match: "Takıldığın konuya uygun",
  format_preference: "Sevdiğin türden",
  attention_span_fit: "Kısa ve rahat",
  difficulty_fit: "Sana uygun seviye",
  duration_penalty: "Biraz uzun",
};

export const STUDENT_FORMAT_LABEL: Record<string, string> = {
  interactive_sim: "Dene ve gör",
  short_video: "İzle",
  reading: "Oku",
};

export const STUDENT_DIFFICULTY_LABEL: Record<string, string> = {
  easy: "Rahat",
  medium: "Biraz zorlayıcı",
  hard: "Meydan okuma",
};

// ---- teacher wording ----
export const SIGNAL_LABEL: Record<string, string> = {
  base: "Konu eşleşmesi",
  misconception_match: "Aktif yanılgı eşleşmesi",
  format_preference: "Format tercihi uyumu",
  attention_span_fit: "Dikkat süresi uyumu",
  difficulty_fit: "Zorluk seviyesi uyumu",
  duration_penalty: "Süre aşımı cezası",
};

export const FORMAT_LABEL: Record<string, string> = {
  interactive_sim: "Etkileşimli simülasyon",
  short_video: "Kısa video",
  reading: "Okuma metni",
};

export const DIFFICULTY_LABEL: Record<string, string> = {
  easy: "Kolay",
  medium: "Orta",
  hard: "Zor",
};

export const label = (map: Record<string, string>, key: string | null | undefined): string =>
  key ? (map[key] ?? key) : "-";
