// Rule-based teaching suggestions for the class page, keyed by topic. Fixed texts, not model
// output: the page labels them as such. The teacher decides.
import type { ClassOutcomeStat, Topic } from "../../api/types";

const WHOLE_CLASS: Record<Topic, readonly string[]> = {
  sivi_basinci: [
    "Deney: farklı yüksekliklerinden delinmiş şişeden fışkıran suyu karşılaştırın.",
    "Uygulama: şekli farklı, derinliği aynı iki kap için tahmin yazdırın.",
  ],
  kati_basinci: [
    "Deney: aynı cismi farklı yüzleriyle kuma koyup izleri karşılaştırın.",
    "Uygulama: kar ayakkabısını ve bıçağın keskin ağzını açıklatın.",
  ],
  gaz_basinci: [
    "Deney: su dolu bardağın ağzını kâğıtla kapatıp ters çevirin.",
    "Uygulama: pipetin ve vantuzun nasıl çalıştığını açıklatın.",
  ],
};

const OTHER: readonly string[] = [
  "Etkinlik: kazanıma uygun kısa bir uygulama yaptırın.",
  "Uygulama: öğrencilerin kendi cümleleriyle açıklamasını isteyin.",
];

export function suggestionsFor(stat: ClassOutcomeStat): readonly string[] {
  if (stat.action === "none") return [];
  const all = stat.topic ? WHOLE_CLASS[stat.topic] : OTHER;
  if (stat.action === "class_review") return all;
  // A few students below the threshold: practice for them, not a whole-class activity.
  return [`Eşik altındaki ${stat.below_threshold} öğrenciye ek çalışma verin.`, all[all.length - 1]];
}
