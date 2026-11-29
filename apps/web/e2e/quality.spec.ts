import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import { ANSWERS, STUDENT, TEACHER, completeChat, overflowOf } from "./helpers";

const WIDTHS = [320, 390, 768, 1024, 1280, 1440];

for (const width of WIDTHS) {
  test(`every page at ${width}px: no overflow, axe clean, no console errors`, async ({ page }) => {
    const errors: string[] = [];
    page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
    page.on("pageerror", (e) => errors.push(e.message));
    await page.setViewportSize({ width, height: 900 });

    const check = async (path: string) => {
      await page.goto(path);
      await expect(page.getByRole("heading", { level: 1 })).toHaveCount(1);
      // wait for data-driven content, not just the shell
      await expect(page.getByText(/Yükleniyor|yükleniyor/)).toHaveCount(0);
      expect(await overflowOf(page), `overflow on ${path}`).toBeLessThanOrEqual(0);
      const { violations } = await new AxeBuilder({ page }).analyze();
      expect(violations, `axe on ${path}`).toEqual([]);
    };

    for (const path of Object.values(STUDENT)) await check(path);
    for (const path of Object.values(TEACHER)) await check(path);

    // same pages again with real data in them (finished task, evidence card)
    await completeChat(page);
    await check(STUDENT.tasks);
    // on phones the side panel is a drawer: open it before using the links
    const openMenu = async () => {
      if (width < 768) await page.getByRole("button", { name: "Menüyü aç" }).click();
    };
    await openMenu();
    await page.getByRole("link", { name: /Öğretmen portalına geç/ }).click();
    await openMenu();
    await page.getByRole("link", { name: "Öğrenme Kanıtları" }).click();
    await expect(page.locator("[data-testid^=evidence-ev_]")).toHaveCount(1);
    expect(await overflowOf(page)).toBeLessThanOrEqual(0);
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);

    // the class summary answers 404 on purpose while no exam result exists (empty state); the browser logs it
    expect(errors.filter((e) => !/status of 404/.test(e))).toEqual([]);
  });
}

test("the whole task is usable with the keyboard only", async ({ page }) => {
  await page.goto(STUDENT.home);
  await expect(page.getByText("Merhaba Ece!")).toBeVisible();

  // sidebar navigation by keyboard
  await page.getByRole("link", { name: "Görevlerim" }).focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { level: 1, name: "Ejderhanı nasıl eğitirsin?" })).toBeVisible();

  for (const [i, a] of ANSWERS.entries()) {
    await page.getByLabel("Cevabını yaz").focus();
    await page.keyboard.type(a);
    await page.keyboard.press("Tab");
    await expect(page.getByRole("button", { name: "Yanıtı gönder" })).toBeFocused();
    await page.keyboard.press("Enter");
    await expect(page.getByText(a, { exact: true })).toBeVisible();
    // input is read-only while a reply is pending
    await expect(page.locator("[data-role=kiko]")).toHaveCount(i + 2);
  }
  // the student sends the evidence on purpose, also by keyboard
  await page.getByTestId("evaluate-button").focus();
  await page.keyboard.press("Enter");
  await expect(page.getByText(/Bu cümle öğretmenine gönderildi/)).toBeVisible();
});

test("focused links show a visible focus ring", async ({ page }) => {
  await page.goto(STUDENT.home);
  await expect(page.getByText("Merhaba Ece!")).toBeVisible();
  await page.keyboard.press("Tab");
  const outline = await page.evaluate(() => {
    const s = getComputedStyle(document.activeElement as Element);
    return { style: s.outlineStyle, width: parseFloat(s.outlineWidth) };
  });
  expect(outline.style).not.toBe("none");
  expect(outline.width).toBeGreaterThanOrEqual(2);
});

test.describe("reduced motion", () => {
  test.use({ reducedMotion: "reduce" });

  test("animations are off and the task still works", async ({ page }) => {
    await page.goto(STUDENT.home);
    await expect(page.getByTestId("kiko-mascot")).toBeVisible();
    const duration = await page.evaluate(() => {
      const el = document.querySelector(".kiko__stage") as Element;
      return parseFloat(getComputedStyle(el).animationDuration);
    });
    expect(duration).toBeLessThan(0.01);
    await completeChat(page);
  });
});

test("touch targets are at least 44px tall on a phone", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 800 });
  for (const path of [STUDENT.home, STUDENT.recommended, TEACHER.demo]) {
    await page.goto(path);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    const heights = await page.evaluate(() =>
      Array.from(document.querySelectorAll("button, a.btn, a.nav__link, a.sidebar__switch")).map(
        (e) => e.getBoundingClientRect().height,
      ),
    );
    expect(heights.length).toBeGreaterThan(0);
    for (const h of heights) expect(h, path).toBeGreaterThanOrEqual(44);
  }
});

test("the page does not auto-scroll on load", async ({ page }) => {
  await page.goto(STUDENT.tasks);
  await expect(page.getByRole("heading", { level: 1, name: "Ejderhanı nasıl eğitirsin?" })).toBeVisible();
  await page.waitForTimeout(300);
  expect(await page.evaluate(() => window.scrollY)).toBe(0);
});
