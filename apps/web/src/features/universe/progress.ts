import type { StudentTwin } from "../../api/types";
import { ROUTES, guidePath } from "../navigation/studentRoutes";
import { explorerLevel, nextLevel, type ExplorerLevel, type NextLevel } from "../twin/level";
import { deriveTreasures } from "./treasures";
import type { PlanetView, Seal } from "./state";

export interface Quest {
  id: "guide" | "proof" | "card";
  title: string;
  detail: string;
  reward: string;
  done: boolean;
  href: string;
}

export interface UniverseHud {
  level: ExplorerLevel;
  next: NextLevel | null;
  energy: number;
  keysEarned: number;
  keysTotal: number;
  planetsOpen: number;
  planetsTotal: number;
  /** Best seal on the playable planet. */
  seal: Seal;
  quests: Quest[];
  questsDone: number;
}

/** Everything the Evren HUD shows, derived from the twin and the planet views (no stored counters). */
export function universeHud(twin: StudentTwin, views: readonly PlanetView[]): UniverseHud {
  const playable = views.find((v) => v.def.playable);
  const keys = playable?.keys ?? { guide: false, proof: false };
  const card = deriveTreasures(twin).some((t) => t.state === "opened");
  const quests: Quest[] = [
    {
      id: "guide",
      title: "Rehberli yolu tamamla",
      detail: "Kiko ile içeriği incele, fikrini yaz, mini soruyu çöz.",
      reward: "Rehber anahtarı · gümüş mühür",
      done: keys.guide,
      href: `#${guidePath("baros")}`,
    },
    {
      id: "proof",
      title: "Simülasyonu tek başına çöz",
      detail: "Kiko'yu ikna et. Bağımsız puanını yalnızca bu artırır.",
      reward: "Kanıt anahtarı · altın mühür",
      done: keys.proof,
      href: `#${ROUTES.mission}`,
    },
    {
      id: "card",
      title: "Bir keşif kartı topla",
      detail: "Sandığı aç, yanılgının doğrusunu kartına yaz.",
      reward: "Koleksiyonuna yeni kart",
      done: card,
      href: `#${ROUTES.collection}`,
    },
  ];
  return {
    level: explorerLevel(twin),
    next: nextLevel(twin),
    energy: twin.kiko_state.energy_level,
    keysEarned: Number(keys.guide) + Number(keys.proof),
    keysTotal: 2,
    planetsOpen: views.filter((v) => v.status !== "locked").length,
    planetsTotal: views.length,
    seal: playable?.seal ?? "none",
    quests,
    questsDone: quests.filter((q) => q.done).length,
  };
}
