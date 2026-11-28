export const SIGNAL_LABEL: Record<string, string> = {
  aktif_yanilgi_eslesmesi: "Yanılgınla eşleşiyor",
  format_tercihi: "Sevdiğin format",
  dikkat_suresi_uyumu: "Süren yeterli",
  zorluk_uyumu: "Uygun zorluk",
};

export const FORMAT_LABEL: Record<string, string> = {
  interactive_sim: "Etkileşimli simülasyon",
  short_video: "Kısa video",
};

export const DIFFICULTY_LABEL: Record<string, string> = {
  easy: "Kolay",
  medium: "Orta",
  hard: "Zor",
};

export const label = (map: Record<string, string>, key: string): string => map[key] ?? key;
