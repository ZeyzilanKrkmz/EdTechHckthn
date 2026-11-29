import type { StudentTwin } from "../../api/types";
import type { BadgeState, IconName } from "../../ui";
import { deriveZones } from "./zones";

export interface BadgeView {
  id: string;
  title: string;
  description: string;
  icon: IconName;
  state: BadgeState;
  /** The written rule that opens it (shown on locked and active slots). */
  unlock: string;
}

const ZONE_BADGES: Record<string, Omit<BadgeView, "state">> = {
  bataklik_gecidi: {
    id: "bataklik_kasifi",
    title: "Bataklık Kaşifi",
    description: "Bataklık Geçidi'ni tamamladın.",
    icon: "shield",
    unlock: "Katı basıncı bölgesini tamamla.",
  },
  derin_deniz_ussu: {
    id: "derin_deniz_kasifi",
    title: "Derin Deniz Kaşifi",
    description: "A Kuyusu ile B Gölü'nü derinlik ve yoğunlukla kendi başına karşılaştırdın.",
    icon: "trophy",
    unlock: "A Kuyusu mu, B Gölü mü? görevini kendi başına çöz.",
  },
  zirve_kampi: {
    id: "zirve_tirmanicisi",
    title: "Zirve Tırmanıcısı",
    description: "Zirve Kampı'na ulaş ve sisi dağıt.",
    icon: "planet",
    unlock: "Derin Deniz Kaşifi rozetini kazan, sonra Zirve Kampı açılır.",
  },
};

/** Vision badges: designed now, not driven by any data yet. */
export const PREVIEW_BADGES: readonly BadgeView[] = [
  {
    id: "soru_avcisi",
    title: "Soru Avcısı",
    description: "Kiko'ya 5 meraklı soru sor.",
    icon: "star",
    unlock: "Kiko'ya 5 meraklı soru sor.",
    state: "preview",
  },
  {
    id: "seri_ustasi",
    title: "Seri Ustası",
    description: "7 gün üst üste göreve katıl.",
    icon: "flame",
    unlock: "7 gün üst üste göreve katıl.",
    state: "preview",
  },
];

/** Real badges come only from the StudentTwin (zone progress), never hard-coded as earned. */
export function deriveBadges(twin: StudentTwin): BadgeView[] {
  return deriveZones(twin).map((zone) => ({
    ...ZONE_BADGES[zone.id],
    state: zone.status === "mastered" ? "earned" : "locked",
  }));
}
