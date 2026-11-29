import { planetById } from "../universe/planets";

export type StudentPage =
  | { kind: "home" }
  | { kind: "universe" }
  | { kind: "planet"; planetId: string }
  | { kind: "guide"; planetId: string }
  | { kind: "mission" }
  | { kind: "collection" }
  | { kind: "recommended" }
  | { kind: "profile" };

export interface ResolvedRoute {
  page: StudentPage;
  /** The sidebar item that stays highlighted for this page. */
  navPath: string;
}

export const ROUTES = {
  home: "/ogrenci/ana-sayfa",
  universe: "/ogrenci/evren",
  mission: "/ogrenci/gorevlerim",
  collection: "/ogrenci/koleksiyonum",
  recommended: "/ogrenci/oneriler",
  profile: "/ogrenci/profil",
} as const;

export const planetPath = (id: string) => `/ogrenci/gezegen/${id}`;
export const guidePath = (id: string) => `/ogrenci/gezegen/${id}/rehber`;

/** Pure: same path, same page. Unknown paths and unplayable planets fall back safely. */
export function resolveStudentRoute(path: string): ResolvedRoute {
  const planet = /^\/ogrenci\/gezegen\/([a-z0-9_-]+)(\/rehber)?$/.exec(path);
  if (planet) {
    const def = planetById(planet[1]);
    if (def?.playable) {
      return {
        page: planet[2] ? { kind: "guide", planetId: def.id } : { kind: "planet", planetId: def.id },
        navPath: ROUTES.universe,
      };
    }
    return { page: { kind: "universe" }, navPath: ROUTES.universe };
  }
  switch (path) {
    case ROUTES.universe:
      return { page: { kind: "universe" }, navPath: ROUTES.universe };
    case ROUTES.mission:
      return { page: { kind: "mission" }, navPath: ROUTES.mission };
    case ROUTES.collection:
      return { page: { kind: "collection" }, navPath: ROUTES.collection };
    case ROUTES.profile:
      // not a sidebar tab: no item stays highlighted
      return { page: { kind: "profile" }, navPath: ROUTES.profile };
    case ROUTES.recommended:
      return { page: { kind: "recommended" }, navPath: ROUTES.recommended };
    default:
      return { page: { kind: "home" }, navPath: ROUTES.home };
  }
}
