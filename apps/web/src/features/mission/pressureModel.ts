/**
 * A deliberately simple, relative model for the Deep Sea scene:
 *   liquid pressure  P  is proportional to  density x depth   (P = k * rho * h)
 * We never print absolute pascals. The numbers are "relative units" so the student compares,
 * and the shape of the container or the total amount of water plays no role in the formula.
 */
export type Water = "fresh" | "salt";

export const DEPTH_M = { narrow: 5, wide: 5 } as const;

/** Relative density: fresh water = 1. Seawater is about 3% denser. */
export const DENSITY: Record<Water, number> = { fresh: 1, salt: 1.03 };

export const WATER_LABEL: Record<Water, string> = { fresh: "Tatlı su", salt: "Tuzlu su" };

export function relativePressure(depthM: number, water: Water): number {
  return depthM * DENSITY[water];
}

export interface Comparison {
  narrow: number;
  wide: number;
  /** 0..1, relative to the larger one: used for bars only. */
  narrowShare: number;
  wideShare: number;
}

/** What fills each tank. */
export interface Fill {
  narrow: Water;
  wide: Water;
}

/** Before the density step both tanks hold the same (fresh) water. */
export const SAME_WATER: Fill = { narrow: "fresh", wide: "fresh" };

/** Density step: the same transfer situation Kiko asks about, one tank fresh and one salt, at the same depth. */
export const FRESH_AND_SALT: Fill = { narrow: "salt", wide: "fresh" };

export function compare(fill: Fill): Comparison {
  const narrow = relativePressure(DEPTH_M.narrow, fill.narrow);
  const wide = relativePressure(DEPTH_M.wide, fill.wide);
  const max = Math.max(narrow, wide);
  return { narrow, wide, narrowShare: narrow / max, wideShare: wide / max };
}

export const formatUnits = (n: number): string => n.toFixed(1).replace(".", ",");

export const formatDensity = (n: number): string => n.toFixed(2).replace(".", ",");
