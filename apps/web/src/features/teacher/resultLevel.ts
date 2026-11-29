/** Below this a result needs support (same default as the class summary). */
const SUPPORT_BELOW = 50;
const GOOD_FROM = 70;

export const percent = (ratio: number) => Math.round(ratio * 100);

export function level(ratio: number, threshold = SUPPORT_BELOW) {
  if (percent(ratio) < threshold) return { key: "low", label: "Desteklenmeli", tone: "danger" } as const;
  if (percent(ratio) < GOOD_FROM) return { key: "mid", label: "Geliştirilebilir", tone: "warning" } as const;
  return { key: "good", label: "İyi", tone: "success" } as const;
}
