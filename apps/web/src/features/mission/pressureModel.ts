/**
 * A deliberately simple, relative model for the Deep Sea scene:
 *   liquid pressure  P  is proportional to  density x depth   (P = k * rho * h)
 * We never print absolute pascals. The numbers are "relative units" so the student compares,
 * and the shape of the container or the total amount of water plays no role in the formula.
 */
export type Water = "fresh" | "salt";

export const DEPTH_M = { well: 50, lake: 10 } as const;

/** Relative density: fresh water = 1. Seawater is about 3% denser. */
export const DENSITY: Record<Water, number> = { fresh: 1, salt: 1.03 };

export const WATER_LABEL: Record<Water, string> = { fresh: "Tatlı su", salt: "Tuzlu su" };

export function relativePressure(depthM: number, water: Water): number {
  return depthM * DENSITY[water];
}

export interface Comparison {
  well: number;
  lake: number;
  /** 0..1, relative to the larger one: used for bars only. */
  wellShare: number;
  lakeShare: number;
}

export function compare(water: Water): Comparison {
  const well = relativePressure(DEPTH_M.well, water);
  const lake = relativePressure(DEPTH_M.lake, water);
  const max = Math.max(well, lake);
  return { well, lake, wellShare: well / max, lakeShare: lake / max };
}

export const formatUnits = (n: number): string => n.toFixed(1).replace(".", ",");

export const formatDensity = (n: number): string => n.toFixed(2).replace(".", ",");
