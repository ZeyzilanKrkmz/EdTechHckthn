import { expect, test } from "@playwright/test";
import { ANSWERS, STUDENT, TEACHER, completeChat, studentNav, teacherNav } from "./helpers";

test.describe("student portal sidebar", () => {
  test("shows student-facing tabs and opens Ana Sayfa by default", async ({ page }) => {
    await page.goto("/");
    const nav = studentNav(page);
    for (const name of ["Ana Sayfa", "Evren", "Görevlerim", "Koleksiyonum", "Sana Önerilenler"]) {
      await expect(nav.getByRole("link", { name })).toBeVisible();
    }
    await expect(nav.getByRole("link", { name: "Ana Sayfa" })).toHaveAttribute("aria-current", "page");
    await expect(page.getByRole("heading", { level: 1, name: "Merhaba Ece!" })).toBeVisible();
    await expect(page.getByTestId("bar-independent")).toContainText("35/100");
  });

  const tabs: [string, string, string][] = [
    ["Evren", "Evren", "#/ogrenci/evren"],
    ["Görevlerim", "Ejderhanı nasıl eğitirsin?", "#/ogrenci/gorevlerim"],
    ["Koleksiyonum", "Koleksiyonum", "#/ogrenci/koleksiyonum"],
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
    await page.getByRole("button", { name: "Yanıtı gönder" }).click();
    await expect(page.locator("[data-role=kiko]")).toHaveCount(2);
    await studentNav(page).getByRole("link", { name: "Evren" }).click();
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

test.describe("profile pages (both portals)", () => {
  test("student: 'Profilim' in the profile menu opens the profile page", async ({ page }) => {
    await page.goto(STUDENT.home);
    await page.getByRole("button", { name: /Profil menüsünü aç/ }).click();
    await page.getByRole("menuitem", { name: "Profilim" }).click();
    await expect(page).toHaveURL(/#\/ogrenci\/profil$/);
    await expect(page.getByRole("heading", { level: 1, name: "Profilim" })).toBeVisible();
    await expect(page.getByTestId("student-profile")).toContainText("Ece");
    await expect(page.getByTestId("twin-story")).toBeVisible();
  });

  test("teacher: 'Profilim' opens the teacher profile page", async ({ page }) => {
    await page.goto(TEACHER.overview);
    await page.getByRole("button", { name: /Profil menüsünü aç/ }).click();
    await page.getByRole("menuitem", { name: "Profilim" }).click();
    await expect(page).toHaveURL(/#\/ogretmen\/profil$/);
    await expect(page.getByRole("heading", { level: 1, name: "Profilim" })).toBeVisible();
    await expect(page.getByTestId("teacher-profile")).toContainText("Demo hesabı");
  });
});

test.describe("Evren game layer", () => {
  test("HUD, quests and Kiko's own words are on the universe page", async ({ page }) => {
    await page.goto(STUDENT.universe);
    await expect(page.getByTestId("explorer-hud")).toContainText("Seviye 2");
    await expect(page.getByTestId("quest-list")).toBeVisible();
    await expect(page.getByTestId("twin-puzzling")).toContainText("kafama yatmıyor");
    await page.getByRole("button", { name: /Kiko, dijital ikizin/ }).click();
    await expect(page.locator(".kiko-twin__bubble")).toContainText("kafama yatmıyor");
  });
});

test.describe("portals stay apart", () => {
  // The only way across is the labelled portal switch in the sidebar; no page content links to the other portal.
  const crossLinks = (page: import("@playwright/test").Page, other: "ogretmen" | "ogrenci") =>
    page.locator(`main a[href*="/${other}/"], main button[data-href*="/${other}/"]`);

  test("no student page has a link or button into the teacher portal", async ({ page }) => {
    for (const path of Object.values(STUDENT)) {
      await page.goto(path);
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      expect(await crossLinks(page, "ogretmen").count(), path).toBe(0);
    }
    await completeChat(page);
    expect(await crossLinks(page, "ogretmen").count(), "closing card").toBe(0);
  });

  test("no teacher page has a link or button into the student portal", async ({ page }) => {
    for (const path of Object.values(TEACHER)) {
      await page.goto(path);
      await expect(page.getByRole("heading", { level: 1 }).first()).toBeVisible();
      expect(await crossLinks(page, "ogrenci").count(), path).toBe(0);
    }
  });

  test("the sidebar switch is the single way across and says it is a demo", async ({ page }) => {
    await page.goto(STUDENT.home);
    await expect(page.getByRole("link", { name: "Öğretmen portalına geç (demo)" })).toHaveCount(1);
    await page.goto(TEACHER.overview);
    await expect(page.getByRole("link", { name: "Öğrenci portalına geç (demo)" })).toHaveCount(1);
  });
});
