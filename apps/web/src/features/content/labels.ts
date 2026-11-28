/**
 * Same content, two audiences, two vocabularies.
 * Student wording is short and friendly; teacher wording is precise and shows the system's reasoning.
 */

// ---- student wording ----
export const STUDENT_SIGNAL_LABEL: Record<string, string> = {
  aktif_yanilgi_eslesmesi: "Takıldığın konuya uygun",
  format_tercihi: "Sevdiğin türden",
  dikkat_suresi_uyumu: "Kısa ve rahat",
  zorluk_uyumu: "Sana uygun seviye",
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
  aktif_yanilgi_eslesmesi: "Aktif yanılgı eşleşmesi",
  format_tercihi: "Format tercihi uyumu",
  dikkat_suresi_uyumu: "Dikkat süresi uyumu",
  zorluk_uyumu: "Zorluk seviyesi uyumu",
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

export const label = (map: Record<string, string>, key: string): string => map[key] ?? key;
