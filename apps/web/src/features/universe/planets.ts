import type { Topic } from "../../api/types";

export interface PlanetDef {
  id: string;
  name: string;
  /** The course unit this planet stands for (8th grade science). */
  unit: string;
  /** Topic whose mastery is the "proof key" of this planet. null = no data yet. */
  focusTopic: Topic | null;
  /** Only planets with real content can be visited. */
  playable: boolean;
}

/**
 * ASSUMED display catalog (CROSS_TEAM_REQUEST: curriculum owner should provide units and order).
 * Only Baros (Basınç) has data in the MVP; the other units are shown as locked previews.
 */
export const PLANETS: readonly PlanetDef[] = [
  { id: "baros", name: "Baros", unit: "Basınç", focusTopic: "sivi_basinci", playable: true },
  { id: "kimara", name: "Kimara", unit: "Madde ve Endüstri", focusTopic: null, playable: false },
  { id: "mekano", name: "Mekano", unit: "Basit Makineler", focusTopic: null, playable: false },
  { id: "enerya", name: "Enerya", unit: "Enerji Dönüşümleri ve Çevre Bilimi", focusTopic: null, playable: false },
  { id: "voltara", name: "Voltara", unit: "Elektrik Yükleri ve Elektrik Enerjisi", focusTopic: null, playable: false },
  { id: "klimya", name: "Klimya", unit: "Mevsimler ve İklim", focusTopic: null, playable: false },
  { id: "genya", name: "Genya", unit: "DNA ve Genetik Kod", focusTopic: null, playable: false },
];

export function planetById(id: string): PlanetDef | undefined {
  return PLANETS.find((p) => p.id === id);
}
