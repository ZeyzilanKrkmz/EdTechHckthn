import type { StudentTwin } from "../../api/types";
import { masteryOf } from "../twin/mastery";

export interface DiscoveryCard {
  title: string;
  text: string;
}

export interface TreasureDef {
  id: string;
  title: string;
  zoneName: string;
  /** The misconception this chest is about (AGENTS.md: KNOWN_MISCONCEPTIONS). */
  misconception: string;
  /** null = no simulation scenario yet, the chest is a preview. */
  scenarioId: string | null;
  card: DiscoveryCard;
}

/** ASSUMED catalog (CROSS_TEAM_REQUEST): one chest per misconception of the Baros unit. */
export const BAROS_TREASURES: readonly TreasureDef[] = [
  {
    id: "derin_deniz",
    title: "Derin Deniz Sandığı",
    zoneName: "Derin Deniz Üssü",
    misconception: "sivi_basinci_kap_sekline_baglidir",
    scenarioId: "derin_deniz_baraj_01",
    card: {
      title: "Basınç kaba değil, derinliğe bağlıdır",
      text: "Aynı derinlikte kap geniş de olsa dar da olsa sıvı basıncı aynıdır. Basıncı derinlik ve sıvının yoğunluğu belirler.",
    },
  },
  {
    id: "bataklik",
    title: "Bataklık Sandığı",
    zoneName: "Bataklık Geçidi",
    misconception: "kati_basinci_sadece_agirliga_baglidir",
    scenarioId: null,
    card: { title: "Katı basıncı yüzeye de bağlıdır", text: "Aynı ağırlık, küçük yüzeye daha büyük basınç uygular." },
  },
  {
    id: "gol",
    title: "Gölet Sandığı",
    zoneName: "Derin Deniz Üssü",
    misconception: "sivi_basinci_sivi_miktarina_baglidir",
    scenarioId: null,
    card: { title: "Sıvı miktarı basıncı belirlemez", text: "Az ya da çok sıvı fark etmez, aynı derinlikte basınç aynıdır." },
  },
  {
    id: "zirve",
    title: "Zirve Sandığı",
    zoneName: "Zirve Kampı",
    misconception: "gaz_basinci_sadece_yukari_etki_eder",
    scenarioId: null,
    card: { title: "Gaz basıncı her yöne etki eder", text: "Gazlar kabın her yüzeyine eşit basınç uygular." },
  },
];

export type TreasureState = "opened" | "ready" | "soon";

export interface TreasureView {
  def: TreasureDef;
  state: TreasureState;
}

/** A chest is opened only when the twin proves it: the misconception is gone AND the topic is mastered. */
export function deriveTreasures(twin: StudentTwin): TreasureView[] {
  const m = masteryOf(twin);
  return BAROS_TREASURES.map((def) => {
    if (def.scenarioId === null) return { def, state: "soon" };
    const resolved = !m.active_misconceptions.includes(def.misconception) && m.status === "mastered";
    return { def, state: resolved ? "opened" : "ready" };
  });
}
