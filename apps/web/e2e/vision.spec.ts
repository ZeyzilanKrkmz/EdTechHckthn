import { expect, test } from "@playwright/test";
import { ANSWERS, STUDENT, TEACHER, completeChat, studentNav, teacherNav } from "./helpers";

test.describe("gamification flow", () => {
  test("the quest stepper follows the conversation and finishes with a celebration", async ({ page }) => {
    await page.goto(STUDENT.tasks);
    const steps = page.getByRole("list", { name: "Keşif yolu" }).getByRole("listitem");
    await expect(steps).toHaveCount(4);
    // Kiko's opening already moves the state to depth_probe (as the real backend does): wait for it first
    await expect(page.locator("[data-role=kiko]")).toHaveCount(1);
    await expect(steps.nth(0)).toHaveAttribute("data-state", "done");
    await expect(steps.nth(1)).toHaveAttribute("data-state", "current");

    await page.getByLabel("Cevabını yaz").fill(ANSWERS[0]);
    await page.getByRole("button", { name: "Yanıtı gönder" }).click();
    await expect(page.locator("[data-role=kiko]")).toHaveCount(2);
    await expect(steps.nth(1)).toHaveAttribute("data-state", "current");

    await expect(page.getByTestId("mission-complete")).toHaveCount(0);
  });

  test("completing the mission shows score change, a new badge and next steps", async ({ page }) => {
    await completeChat(page);
    const done = page.getByTestId("mission-complete");
    await expect(done.getByRole("heading", { name: "Kiko'yu ikna ettin!" })).toBeVisible();
    await expect(page.getByTestId("score-change")).toContainText("70/100");
    await expect(page.getByTestId("new-badge")).toContainText("Derin Deniz Kaşifi");
    const steps = page.getByRole("list", { name: "Keşif yolu" }).getByRole("listitem");
    for (let i = 0; i < 4; i++) await expect(steps.nth(i)).toHaveAttribute("data-state", "done");

    await done.getByRole("link", { name: "Ne öğrendim?" }).click();
    await expect(page.getByTestId("badge-derin_deniz_kasifi")).toHaveAttribute("data-state", "earned");
  });

  test("badges come from progress: earned, locked and clearly marked previews", async ({ page }) => {
    await page.goto(STUDENT.badges);
    await expect(page.getByTestId("badge-bataklik_kasifi")).toHaveAttribute("data-state", "earned");
    // the first badge that is not earned yet is the open slot on the route
    await expect(page.getByTestId("badge-derin_deniz_kasifi")).toHaveAttribute("data-state", "active");
    await expect(page.getByTestId("badge-zirve_tirmanicisi")).toHaveAttribute("data-state", "locked");
    for (const id of ["soru_avcisi", "seri_ustasi"]) {
      const badge = page.getByTestId(`badge-${id}`);
      await expect(badge).toHaveAttribute("data-state", "preview");
      await expect(badge).toContainText(/\d\d/);
    }
  });

  test("home shows progress bars and vision features labelled as previews", async ({ page }) => {
    await page.goto(STUDENT.home);
    await expect(page.getByTestId("bar-independent")).toContainText("35/100");
    await expect(page.getByTestId("bar-assisted")).toContainText("70/100");
    await expect(page.getByTestId("bar-energy")).toContainText("62/100");
    const upcoming = page.getByTestId("upcoming");
    await expect(upcoming).toContainText("Önizleme: bu özellikler henüz açık değil");
    await expect(upcoming).toContainText("Günlük seri");
    await expect(upcoming).toContainText("Kiko kostümleri");
  });
});

test.describe("Kiko Keşif Atlası theme", () => {
  test("student and teacher screens share one token set", async ({ page }) => {
    const accent = () =>
      page.locator(".shell").evaluate((el) => getComputedStyle(el).getPropertyValue("--color-accent").trim());

    await page.goto(STUDENT.home);
    await expect(page.locator(".shell")).toHaveAttribute("data-theme", "student");
    const studentAccent = await accent();
    expect(studentAccent).toContain("oklch");

    await page.goto(TEACHER.overview);
    await expect(page.locator(".shell")).toHaveAttribute("data-theme", "teacher");
    expect(await accent()).toBe(studentAccent);
  });

  test("atlas look: one calm sans and a flat page", async ({ page }) => {
    await page.goto(STUDENT.home);
    const title = page.getByRole("heading", { level: 1 });
    await expect(title).toBeVisible();
    expect(await title.evaluate((el) => getComputedStyle(el).fontFamily)).toContain("Nunito");
    const canvas = await page.locator(".shell__main").evaluate((el) => getComputedStyle(el).backgroundImage);
    expect(canvas).toBe("none");
  });
});

test.describe("teacher: content and data entry", () => {
  test("content review lists only what students are shown, with a student filter", async ({ page }) => {
    await page.goto(TEACHER.content);
    await expect(page.getByText(/en uygun içerikleri seçip sunuyoruz/)).toBeVisible();
    const shown = page.getByTestId("review-cnt_sivi_04");
    await expect(shown).toContainText("cnt_sivi_04");
    await expect(shown).toContainText("100/100");
    await expect(shown).toContainText("1 öğrenciye gösteriliyor");
    // http content is hidden by the student rule and not listed for the teacher either
    await expect(page.getByTestId("review-cnt_sivi_07")).toHaveCount(0);
    await expect(page.locator("[data-students]")).toHaveCount(3);
    await page.getByLabel("Öğrenci").selectOption("stu_ece_8a");
    await expect(shown).toContainText("Bu öğrenciye gösteriliyor");
  });

  test("the profile page is read-only: measured values and no entry form", async ({ page }) => {
    await page.goto(TEACHER.profiles);
    await expect(page.getByText(/elle girilmez/)).toBeVisible();
    await expect(page.getByRole("heading", { name: /Ece · mevcut profil/ })).toBeVisible();
    await expect(page.getByRole("textbox")).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Taslağı kontrol et" })).toHaveCount(0);
  });

  test("evidence card says who did what: the system, the AI suggestion and the teacher's pending decision", async ({ page }) => {
    await completeChat(page);
    await page.getByRole("link", { name: /Öğretmen portalına geç/ }).click();
    await teacherNav(page).getByRole("link", { name: "Öğrenme Kanıtları" }).click();
    const card = page.locator("[data-testid^=evidence-ev_]");
    await expect(card).toContainText("İncelemenizi bekliyor");
    await expect(page.getByTestId("evidence-system")).toContainText("Sistemin yaptığı (otomatik): Bağımsız skor +35 güncellendi");
    await expect(card).toContainText("AI'ın önerisi");
    await expect(page.getByTestId("evidence-next")).toContainText("ipucusuz kısa bir doğrulama");
    await expect(card).toContainText("Kanıtı onaylama ve ek kanıt isteme yakında.");
    // no decision buttons exist yet, and none pretend to work
    await expect(card.getByRole("button")).toHaveCount(0);
  });

  test("student and teacher see the same content with different vocabulary", async ({ page }) => {
    await page.goto(STUDENT.recommended);
    await expect(page.getByTestId("content-cnt_sivi_04")).toContainText("Dene ve gör");
    await studentNav(page).getByRole("link", { name: "Ana Sayfa" }).click();
    await page.getByRole("link", { name: /Öğretmen portalına geç/ }).click();
    await teacherNav(page).getByRole("link", { name: "İçerik Önerileri" }).click();
    await expect(page.getByTestId("review-cnt_sivi_04")).toContainText("Etkileşimli simülasyon");
  });
});
