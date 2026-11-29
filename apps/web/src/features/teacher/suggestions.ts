// Rule-based teaching suggestions for the class page, keyed by topic. Fixed texts, not model
// output: the page labels them as such. The teacher decides.
import type { ClassOutcomeStat, Topic } from "../../api/types";

const WHOLE_CLASS: Record<Topic, readonly string[]> = {
  sivi_basinci: [
    "Yeniden anlatın: sıvı basıncını derinlik ve sıvının yoğunluğu üzerinden kurun.",
    "Deneyle gösterin: farklı yüksekliklerinden delinmiş bir şişeden fışkıran suyu karşılaştırın.",
    "Uygulatın: şekli farklı, derinliği aynı iki kap için tahmin ve gerekçe yazdırın.",
  ],
  kati_basinci: [
    "Yeniden anlatın: katı basıncını ağırlık ve temas yüzeyi üzerinden kurun.",
    "Deneyle gösterin: aynı cismi farklı yüzleri üzerine kuma koyup izleri karşılaştırın.",
    "Uygulatın: kar ayakkabısı ve bıçağın keskin ağzı örneklerini açıklatın.",
  ],
  gaz_basinci: [
    "Yeniden anlatın: açık hava basıncını günlük örneklerle kurun.",
    "Deneyle gösterin: su dolu bardağın ağzını kâğıtla kapatıp ters çevirin.",
    "Uygulatın: pipet ve vantuzun nasıl çalıştığını açıklatın.",
  ],
};

const OTHER: readonly string[] = [
  "Yeniden anlatın: konuyu farklı bir örnek üzerinden tekrar edin.",
  "Etkinlikle gösterin: kazanıma uygun kısa bir uygulama yaptırın.",
  "Uygulatın: öğrencilerin kendi cümleleriyle açıklamasını isteyin.",
];

export function suggestionsFor(stat: ClassOutcomeStat): readonly string[] {
  if (stat.action === "none") return [];
  const all = stat.topic ? WHOLE_CLASS[stat.topic] : OTHER;
  if (stat.action === "class_review") return all;
  // A few students below the threshold: practice for them, not a whole-class repeat.
  return [`Eşik altındaki ${stat.below_threshold} öğrenciye ek çalışma verin.`, all[2]];
}
