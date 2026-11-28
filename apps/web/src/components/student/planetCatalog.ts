import { PLANETS, type PlanetDef } from "../../features/universe/planets";

/**
 * Presentation data of each planet: OKLCH colors (the only place planets get their own colors),
 * the area (unit) it stands for, a short description and its signature motion.
 */
export interface PlanetStyle {
  base: string;
  light: string;
  dark: string;
  glow: string;
}

export interface CatalogPlanet extends PlanetDef {
  style: PlanetStyle;
  description: string;
  /** What moves on this planet: the identity of its artwork. */
  signature: string;
}

const STYLE: Record<string, PlanetStyle> = {
  baros: { base: "oklch(0.684 0.105 301)", light: "oklch(0.84 0.065 301)", dark: "oklch(0.5 0.12 301)", glow: "oklch(0.92 0.05 320)" },
  kimara: { base: "oklch(0.62 0.12 235)", light: "oklch(0.85 0.08 220)", dark: "oklch(0.42 0.12 250)", glow: "oklch(0.92 0.05 200)" },
  mekano: { base: "oklch(0.7 0.14 55)", light: "oklch(0.86 0.1 75)", dark: "oklch(0.5 0.13 45)", glow: "oklch(0.92 0.08 85)" },
  enerya: { base: "oklch(0.46 0.1 200)", light: "oklch(0.85 0.15 160)", dark: "oklch(0.32 0.08 230)", glow: "oklch(0.8 0.16 330)" },
  voltara: { base: "oklch(0.42 0.12 260)", light: "oklch(0.9 0.15 100)", dark: "oklch(0.3 0.1 270)", glow: "oklch(0.78 0.12 215)" },
  klimya: { base: "oklch(0.66 0.1 215)", light: "oklch(0.88 0.06 200)", dark: "oklch(0.5 0.1 235)", glow: "oklch(0.9 0.05 95)" },
  genya: { base: "oklch(0.58 0.17 5)", light: "oklch(0.82 0.1 20)", dark: "oklch(0.4 0.15 350)", glow: "oklch(0.9 0.08 150)" },
};

const INFO: Record<string, { description: string; signature: string }> = {
  baros: {
    description: "Sıvıların ve katıların uyguladığı basıncı keşfet: dar kuyular, geniş göller ve derin denizler seni bekliyor.",
    signature: "Basınç katmanları ve basınç dalgaları",
  },
  kimara: { description: "Maddenin yapısını ve endüstrideki kullanımını araştıracağın gezegen.", signature: "Kristal kırıkları" },
  mekano: { description: "Kuvveti kolaylaştıran basit makinelerin gezegeni.", signature: "Dişli yörüngeleri" },
  enerya: { description: "Enerjinin dönüşümünü ve çevreye etkisini izleyeceğin gezegen.", signature: "Aurora ve enerji akışı" },
  voltara: { description: "Elektrik yükleri ve elektrik enerjisinin gezegeni.", signature: "Elektrik ve manyetik arklar" },
  klimya: { description: "Mevsimlerin ve iklimin nasıl oluştuğunu keşfedeceğin gezegen.", signature: "İklim kuşakları" },
  genya: { description: "DNA ve genetik kodun gezegeni.", signature: "Çift sarmal ve hücresel yapı" },
};

export const PLANET_CATALOG: readonly CatalogPlanet[] = PLANETS.map((def) => ({
  ...def,
  style: STYLE[def.id],
  description: INFO[def.id].description,
  signature: INFO[def.id].signature,
}));

export function catalogPlanet(id: string): CatalogPlanet | undefined {
  return PLANET_CATALOG.find((p) => p.id === id);
}
