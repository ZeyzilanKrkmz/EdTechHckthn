// Görev listesi backend'den (GET /api/scenarios); adım adları göreve göre. Durum makinesi,
// kanıt ve karar backend'de kalır; bu dosya yalnız sunum verisi üretir.
import { useQuery } from "@tanstack/react-query";
import { request } from "../../api/client";
import type { ScenarioSummary, Zone } from "../../api/types";
import type { Step } from "../../ui";
import { MISSION_STEPS } from "../mission/fsm";

export function useScenarios() {
  return useQuery({
    queryKey: ["scenarios"],
    queryFn: () => request<ScenarioSummary[]>("/api/scenarios"),
    staleTime: Infinity, // görev listesi oturum boyunca değişmez
  });
}

export function scenariosForZone(all: readonly ScenarioSummary[], zone: Zone): ScenarioSummary[] {
  return all.filter((s) => s.zone === zone);
}

/** Dört görünür adım; 1. ve 2. aşamanın adları görevden gelir. */
export function stepsFor(summary: ScenarioSummary): readonly Step[] {
  const title = (state: "depth_probe" | "density_transfer") =>
    summary.stages.find((s) => s.state === state)?.title;
  const first = title("depth_probe");
  const second = title("density_transfer");
  if (!first || !second) return MISSION_STEPS;
  return MISSION_STEPS.map((step) => {
    if (step.id === "depth_probe") {
      return { ...step, label: `${first} aşaması`, description: `${first}: Kiko'ya fikrini ve nedenini anlat.` };
    }
    if (step.id === "density_transfer") {
      return { ...step, label: `${second} aşaması`, description: "Yeni durum: tahminini ve nedenini yaz." };
    }
    return step;
  });
}
