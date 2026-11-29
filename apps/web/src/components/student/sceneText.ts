import type { MissionStage } from "../../features/mission/fsm";

export const FOG_DESC = "Sahne sisle kaplı. Önce tahminini Kiko'ya anlat; sonra tanklar görünecek.";

export const STAGE_DESC: Record<MissionStage, string> = {
  misconception_present: "Geniş ve dar iki tank yan yana; ikisinde de su 5 metre. Henüz ölçüm gösterilmiyor.",
  depth_probe: "İki tankta da su 5 metre yüksekliğinde. Cetvel gösteriliyor.",
  density_transfer: "Aynı su yüksekliğinde biri tatlı, biri tuzlu su dolu iki tank. Dipteki basınç okları gösteriliyor.",
  ready_to_evaluate: "Göreli basınç çubukları iki tankı karşılaştırıyor.",
  completed: "Kanıt gönderildi. Sahne sakin duruma geçti.",
};
