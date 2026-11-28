import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import { STUDENT } from "./helpers";

test.describe("Kiko's first-visit introduction", () => {
  // a brand-new student: nothing stored yet
  test.use({ storageState: { cookies: [], origins: [] } });

  test("appears after the page settles, stays until closed, and does not come back", async ({ page }) => {
    await page.goto(STUDENT.home);
    const bubble = page.getByTestId("kiko-welcome");
    await expect(bubble).toBeVisible({ timeout: 4000 });
    await expect(bubble).toContainText("Merhaba, ben Kiko!");
    await expect(bubble).toContainText(/Cevapları senin yerine (vermeyeceğim|vermem)/);
    // it does not disappear on its own
    await page.waitForTimeout(2500);
    await expect(bubble).toBeVisible();
    // and it does not cover the main content's primary action
    await expect(page.getByRole("link", { name: "Göreve devam et" })).toBeVisible();
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);

    await bubble.getByRole("button", { name: "Kiko'nun mesajını kapat" }).click();
    await expect(bubble).toHaveCount(0);

    // route changes and reloads do not bring it back
    await page.goto(STUDENT.universe);
    await page.reload();
    await page.waitForTimeout(1500);
    await expect(page.getByTestId("kiko-welcome")).toHaveCount(0);
  });

  test("the profile menu can show it again", async ({ page }) => {
    await page.addInitScript(() => localStorage.setItem("kiko:welcome:v1:stu_ece_8a", "seen"));
    await page.goto(STUDENT.home);
    await page.getByRole("button", { name: /Ece/ }).click();
    await page.getByRole("menuitem", { name: "Kiko'yu tanı" }).click();
    await expect(page.getByTestId("kiko-welcome")).toBeVisible();
  });
});

test.describe("Kiko on the universe map", () => {
  test("is a real button that greets and selects the active planet", async ({ page }) => {
    await page.goto(STUDENT.universe);
    const kiko = page.getByRole("button", { name: /Kiko, dijital ikizin/ });
    await expect(kiko).toBeVisible();
    await page.getByTestId("gnode-baros").focus();
    await kiko.focus();
    await page.keyboard.press("Enter");
    await expect(page.getByText(/Rotamız Baros gezegeninden başlıyor/)).toBeVisible();
    await expect(page.getByTestId("galaxy-info")).toHaveAttribute("data-planet", "baros");
  });
});

test.describe("card interactions", () => {
  test("an interactive card lifts on hover without moving its neighbours", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 1000 });
    await page.goto(STUDENT.home);
    const card = page.locator(".sc.fx-card").first();
    const neighbour = page.locator(".sc").nth(1);
    await card.scrollIntoViewIfNeeded();
    const before = await card.boundingBox();
    const neighbourBefore = await neighbour.boundingBox();
    await card.hover();
    await page.waitForTimeout(400);
    const lifted = await card.evaluate((el) => getComputedStyle(el).transform);
    expect(lifted).not.toBe("none");
    const after = await card.boundingBox();
    expect(Math.abs(before!.y - after!.y)).toBeLessThanOrEqual(4.5);
    expect(await neighbour.boundingBox()).toEqual(neighbourBefore);
  });

  test("with reduced motion a hovered card does not move", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.setViewportSize({ width: 1440, height: 1000 });
    await page.goto(STUDENT.home);
    const card = page.locator(".sc.fx-card").first();
    await card.hover();
    await page.waitForTimeout(300);
    expect(await card.evaluate((el) => getComputedStyle(el).transform)).toBe("none");
  });

  test("the primary button uses the shared gradient and keeps a visible focus ring", async ({ page }) => {
    await page.goto(STUDENT.home);
    const cta = page.getByRole("link", { name: "Göreve devam et" });
    expect(await cta.evaluate((el) => getComputedStyle(el).backgroundImage)).toContain("gradient");
    await cta.focus();
    await page.keyboard.press("Tab");
    await page.keyboard.press("Shift+Tab");
    expect(await cta.evaluate((el) => getComputedStyle(el).outlineStyle)).toBe("solid");
  });
});

test.describe("answer box keyboard flow", () => {
  test("Enter sends, Shift+Enter adds a line, focus returns to the box", async ({ page }) => {
    await page.goto(STUDENT.tasks);
    const box = page.getByLabel("Cevabını yaz");
    await box.fill("Derinlik önemli");
    await box.press("Shift+Enter");
    await expect(box).toHaveValue("Derinlik önemli
");
    await box.fill("Derinlik önemli");
    await box.press("Enter");
    await expect(page.getByText("Derinlik önemli", { exact: true })).toBeVisible();
    await expect(box).toBeFocused();
    // an empty box never sends
    await box.press("Enter");
    await expect(page.locator("[data-role=student]")).toHaveCount(1);
  });
});
