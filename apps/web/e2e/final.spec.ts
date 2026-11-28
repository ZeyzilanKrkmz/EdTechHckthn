import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

const ANSWERS = ["Kap şekli önemli", "Derinlik arttıkça basınç artar", "Yoğunluk büyükse basınç artar"];

async function completeChat(page: Page) {
  for (const a of ANSWERS) {
    await page.getByLabel("Cevabını yaz").fill(a);
    await page.getByRole("button", { name: "Gönder" }).click();
    await expect(page.getByText(a, { exact: true })).toBeVisible();
  }
  await expect(page.getByText("Bağımsız skor: 70")).toBeVisible();
}

test("entire demo is usable with the keyboard only", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Merhaba Ece!")).toBeVisible();

  // view switch via keyboard
  await page.getByRole("button", { name: "Öğretmen" }).focus();
  await page.keyboard.press("Enter");
  await expect(page.getByText("Öğretmen paneli")).toBeVisible();
  await page.getByRole("button", { name: "Öğrenci" }).focus();
  await page.keyboard.press("Enter");

  // answer through the chat using Tab + Enter only
  for (const [i, a] of ANSWERS.entries()) {
    await page.getByLabel("Cevabını yaz").focus();
    await page.keyboard.type(a);
    await page.keyboard.press("Tab");
    await expect(page.getByRole("button", { name: "Gönder" })).toBeFocused();
    await page.keyboard.press("Enter");
    await expect(page.getByText(a, { exact: true })).toBeVisible();
    // wait for Kiko's reply (input is read-only while a reply is pending)
    await expect(page.locator("[data-role=kiko]")).toHaveCount(i + 2);
  }
  await expect(page.getByText("Bağımsız skor: 70")).toBeVisible();
});

test("focused controls show a visible focus ring", async ({ page }) => {
  await page.goto("/");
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

  test("animations are disabled and the whole task still works", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByTestId("kiko-mascot")).toBeVisible();
    const duration = await page.evaluate(() => {
      const el = document.querySelector(".kiko__stage") as Element;
      return parseFloat(getComputedStyle(el).animationDuration);
    });
    expect(duration).toBeLessThan(0.01);
    await completeChat(page);
    await page.getByRole("button", { name: "Öğretmen" }).click();
    await expect(page.locator("[data-testid^=evidence-ev_]")).toHaveCount(1);
  });
});

for (const width of [360, 768, 1024, 1440]) {
  test(`complete demo at ${width}px: no overflow, no console errors, axe clean`, async ({ page }) => {
    const errors: string[] = [];
    page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
    page.on("pageerror", (e) => errors.push(e.message));
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/");
    await expect(page.getByTestId("content-cnt_sivi_04")).toBeVisible();

    const overflow = () =>
      page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(await overflow()).toBeLessThanOrEqual(0);
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);

    await completeChat(page);
    expect(await overflow()).toBeLessThanOrEqual(0);
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);

    await page.getByRole("button", { name: "Öğretmen" }).click();
    await expect(page.locator("[data-testid^=evidence-ev_]")).toHaveCount(1);
    expect(await overflow()).toBeLessThanOrEqual(0);
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);

    expect(errors).toEqual([]);
  });
}

test("touch targets of primary controls are at least 44px tall", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await page.goto("/");
  await expect(page.getByTestId("content-cnt_sivi_04")).toBeVisible();
  const heights = await page.evaluate(() =>
    Array.from(document.querySelectorAll("button, a.btn")).map((e) => e.getBoundingClientRect().height),
  );
  expect(heights.length).toBeGreaterThan(0);
  for (const h of heights) expect(h).toBeGreaterThanOrEqual(44);
});
