export const SCENARIO_ID = "derin_deniz_baraj_01";

/**
 * Sent once when the mission starts. The backend answers with Kiko's real opening (two tanks and
 * "Benim tahminim"), so the first Kiko message comes from one place only.
 */
export const OPENING_MESSAGE = "Başlayalım!";

/**
 * Used only if the opening request fails (offline, timeout): the task must never be blocked.
 * Same wording as the backend opening: Kiko's idea is presented as a guess, never as a fact.
 */
export const KIKO_OPENING =
  "Merhaba kaşif! Bir denizaltı için hangisi daha riskli: dar ama 50 metre derin A Kuyusu mu, geniş ama 10 metre derin ve daha fazla su içeren B Gölü mü? Benim bir tahminim var ama emin değilim: geniş tankın dibine daha çok basınç biner, çünkü içinde çok daha fazla su var. Sen ne düşünüyorsun?";
