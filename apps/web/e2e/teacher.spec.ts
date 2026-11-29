import { expect, test } from "@playwright/test";
import { STUDENT, TEACHER, completeChat, teacherNav } from "./helpers";

test("before any demo: scores are 35 / 70 and the evidence list is empty", async ({ page }) => {
  await page.goto(TEACHER.overview);
  await expect(page.getByTestId("score-independent")).toContainText("35");
  await expect(page.getByTestId("score-assisted")).toContainText("70");
  await page.goto(TEACHER.evidence);
  await expect(page.getByTestId("evidence-empty")).toBeVisible();
});

test("a finished student task shows up in the teacher portal without a reload", async ({ page }) => {
  await completeChat(page);
  // switch portal through the in-app link (no page reload, mock state is kept)
  await page.getByRole("link", { name: /Öğretmen portalına geç/ }).click();

  await expect(page.getByTestId("score-independent")).toContainText("70");
  await expect(page.getByTestId("score-assisted")).toContainText("70");

  await teacherNav(page).getByRole("link", { name: "Öğrenme Kanıtları" }).click();
  const card = page.locator("[data-testid^=evidence-ev_]");
  await expect(card).toHaveCount(1);
  await expect(card.getByText(/Yoğunluk büyükse basınç artar/)).toBeVisible();
  await expect(card.getByText("AI'ın önerisi")).toBeVisible();
  await expect(card).toHaveAttribute("data-state", "suggests_resolved");
});

test("demo reset restores Ece's initial state", async ({ page }) => {
  await completeChat(page);
  await page.getByRole("link", { name: /Öğretmen portalına geç/ }).click();
  await teacherNav(page).getByRole("link", { name: "Demo Ayarları" }).click();
  await page.getByRole("button", { name: "Demoyu sıfırlamayı başlat" }).click();
  await expect(page.getByRole("alertdialog")).toBeVisible();
  await page.getByRole("button", { name: "Demoyu şimdi sıfırla" }).click();
  await expect(page.getByText("Demo başlangıç durumuna döndü.")).toBeVisible();

  await teacherNav(page).getByRole("link", { name: "Öğrenme Kanıtları" }).click();
  await expect(page.getByTestId("evidence-empty")).toBeVisible();
  await teacherNav(page).getByRole("link", { name: "Genel Bakış" }).click();
  await expect(page.getByTestId("score-independent")).toContainText("35");

  await page.getByRole("link", { name: /Öğrenci portalına geç/ }).click();
  await expect(page.getByTestId("bar-independent")).toContainText("35/100");
  await page.goto(STUDENT.planet);
  await expect(page.getByTestId("zone-derin_deniz_ussu")).toHaveAttribute("data-status", "needs_simulation");
});

test.describe("dashboard failure", () => {
  test.use({ serviceWorkers: "block" });

  test("shows an error with retry", async ({ page }) => {
    await page.route("**/api/teacher/dashboard", (r) => r.fulfill({ status: 500, body: "{}" }));
    await page.goto(TEACHER.overview);
    await expect(page.getByRole("button", { name: "Tekrar dene" })).toBeVisible();
  });
});

test("class analysis (mock): groups, stage difficulty and a cited assistant answer", async ({ page }) => {
  await page.goto(TEACHER.classAi);
  await expect(page.getByRole("heading", { level: 1, name: "Sınıf Analizi" })).toBeVisible();
  await expect(page.locator("[data-testid^=group-]").first()).toBeVisible();
  await expect(page.locator("[data-testid^=stage-]").first()).toBeVisible();
  await page.getByRole("button", { name: /Yoğunluk|takıldı|takılan/i }).first().click();
  await expect(page.getByTestId("assistant-answer")).toBeVisible();
  await expect(page.getByTestId("assistant-answer").getByText("Örnek veri")).toBeVisible();
  await expect(page.locator(".assistant__cite").first()).toBeVisible();
});
