import { expect, type Page } from "@playwright/test";

export const ANSWERS = [
  "Kap şekli önemli",
  "Derinlik arttıkça basınç artar",
  "Yoğunluk büyükse basınç artar",
];

export const STUDENT = {
  home: "/#/ogrenci/ana-sayfa",
  universe: "/#/ogrenci/evren",
  planet: "/#/ogrenci/gezegen/baros",
  guide: "/#/ogrenci/gezegen/baros/rehber",
  tasks: "/#/ogrenci/gorevlerim",
  badges: "/#/ogrenci/koleksiyonum",
  recommended: "/#/ogrenci/oneriler",
  profile: "/#/ogrenci/profil",
};

export const TEACHER = {
  overview: "/#/ogretmen/genel-bakis",
  profiles: "/#/ogretmen/ogrenciler",
  evidence: "/#/ogretmen/kanitlar",
  content: "/#/ogretmen/icerikler",
  demo: "/#/ogretmen/demo",
  profile: "/#/ogretmen/profil",
  classAi: "/#/ogretmen/sinif-analizi",
  exams: "/#/ogretmen/sinavlar",
  classOutcomes: "/#/ogretmen/sinif",
};

export function studentNav(page: Page) {
  return page.getByRole("navigation", { name: "Öğrenci menüsü" });
}

export function teacherNav(page: Page) {
  return page.getByRole("navigation", { name: "Öğretmen menüsü" });
}

/** Answers Kiko's three questions on the "Görevlerim" tab and waits for the evidence. */
export async function completeChat(page: Page) {
  await page.goto(STUDENT.tasks);
  for (const [i, a] of ANSWERS.entries()) {
    await page.getByLabel("Cevabını yaz").fill(a);
    await page.getByRole("button", { name: "Yanıtı gönder" }).click();
    await expect(page.getByText(a, { exact: true })).toBeVisible();
    await expect(page.locator("[data-role=kiko]")).toHaveCount(i + 2);
  }
  // the evidence is only created when the student asks for it
  await page.getByTestId("evaluate-button").click();
  await expect(page.getByText(/Bu cümle öğretmenine gönderildi/)).toBeVisible();
}

export function overflowOf(page: Page) {
  return page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
}
