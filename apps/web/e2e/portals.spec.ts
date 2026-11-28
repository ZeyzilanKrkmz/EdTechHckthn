import { expect, test } from "@playwright/test";
import { ANSWERS, STUDENT, TEACHER, studentNav, teacherNav } from "./helpers";

test.describe("student portal sidebar", () => {
  test("shows student-facing tabs and opens Ana Sayfa by default", async ({ page }) => {
    await page.goto("/");
    const nav = studentNav(page);
    for (const name of ["Ana Sayfa", "Gezegenim", "Görevlerim", "Rozetlerim", "Sana Önerilenler"]) {
      await expect(nav.getByRole("link", { name })).toBeVisible();
    }
    await expect(nav.getByRole("link", { name: "Ana Sayfa" })).toHaveAttribute("aria-current", "page");
    await expect(page.getByRole("heading", { level: 1, name: "Merhaba Ece!" })).toBeVisible();
    await expect(page.getByTestId("bar-independent")).toContainText("35/100");
  });

  const tabs: [string, string, string][] = [
    ["Gezegenim", "Baros Gezegeni", "#/ogrenci/gezegenim"],
    ["Görevlerim", "Derin Deniz Görevi", "#/ogrenci/gorevlerim"],
    ["Rozetlerim", "Rozetlerim", "#/ogrenci/rozetlerim"],
    ["Sana Önerilenler", "Sana Önerilenler", "#/ogrenci/oneriler"],
  ];
  for (const [link, heading, hash] of tabs) {
    test(`"${link}" tab shows only its own page`, async ({ page }) => {
      await page.goto("/");
      await studentNav(page).getByRole("link", { name: link }).click();
      await expect(page.getByRole("heading", { level: 1, name: heading })).toBeVisible();
      expect(new URL(page.url()).hash).toBe(hash);
      await expect(page.getByRole("heading", { level: 1 })).toHaveCount(1);
    });
  }

  test("deep links work and unknown paths fall back to Ana Sayfa", async ({ page }) => {
    await page.goto(STUDENT.planet);
    await expect(page.getByRole("heading", { level: 1, name: "Baros Gezegeni" })).toBeVisible();
    await page.goto("/#/ogrenci/yok");
    await expect(page.getByRole("heading", { level: 1, name: "Merhaba Ece!" })).toBeVisible();
  });

  test("Kiko stays in the sidebar on every student tab", async ({ page }) => {
    for (const path of Object.values(STUDENT)) {
      await page.goto(path);
      await expect(page.getByTestId("kiko-mascot")).toBeVisible();
    }
  });

  test("the conversation survives switching tabs", async ({ page }) => {
    await page.goto(STUDENT.tasks);
    await page.getByLabel("Cevabını yaz").fill(ANSWERS[0]);
    await page.getByRole("button", { name: "Gönder" }).click();
    await expect(page.locator("[data-role=kiko]")).toHaveCount(2);
    await studentNav(page).getByRole("link", { name: "Gezegenim" }).click();
    await studentNav(page).getByRole("link", { name: "Görevlerim" }).click();
    await expect(page.getByText(ANSWERS[0], { exact: true })).toBeVisible();
    await expect(page.locator("[data-role=kiko]")).toHaveCount(2);
  });
});

test.describe("teacher portal sidebar", () => {
  test("shows teacher-facing tabs", async ({ page }) => {
    await page.goto(TEACHER.overview);
    const nav = teacherNav(page);
    for (const name of ["Genel Bakış", "Öğrenci Profilleri", "Öğrenme Kanıtları", "İçerik Önerileri", "Demo Ayarları"]) {
      await expect(nav.getByRole("link", { name })).toBeVisible();
    }
    await expect(nav.getByRole("link", { name: "Genel Bakış" })).toHaveAttribute("aria-current", "page");
    await expect(page.getByTestId("kiko-mascot")).toHaveCount(0);
  });

  const tabs: [string, string][] = [
    ["Genel Bakış", "Genel Bakış"],
    ["Öğrenci Profilleri", "Öğrenci Profilleri"],
    ["Öğrenme Kanıtları", "Öğrenme Kanıtları"],
    ["İçerik Önerileri", "İçerik Önerileri"],
    ["Demo Ayarları", "Demo Ayarları"],
  ];
  for (const [link, heading] of tabs) {
    test(`"${link}" tab shows its own page`, async ({ page }) => {
      await page.goto(TEACHER.overview);
      await teacherNav(page).getByRole("link", { name: link }).click();
      await expect(page.getByRole("heading", { level: 1, name: heading })).toBeVisible();
    });
  }

  test("AI notice is visible on the pages that show AI output", async ({ page }) => {
    for (const path of [TEACHER.overview, TEACHER.evidence]) {
      await page.goto(path);
      await expect(page.getByTestId("ai-notice")).toContainText("kesin karar değildir");
    }
  });
});

test("demo links switch between the two portals", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: /Öğretmen portalına geç/ }).click();
  await expect(page.getByText("Öğretmen Portalı")).toBeVisible();
  await page.getByRole("link", { name: /Öğrenci portalına geç/ }).click();
  await expect(page.getByText("Öğrenci Portalı")).toBeVisible();
});
