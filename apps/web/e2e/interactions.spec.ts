import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import { eceTwin } from "../src/mocks/data";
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
    // Kiko greets with the twin's own words (measured data), not a fixed route hint
    await expect(page.locator(".kiko-twin__bubble")).toContainText(/Merhaba!.*kafama yatmıyor/);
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
    await expect(box).toHaveValue("Derinlik önemli\n");
    await box.fill("Derinlik önemli");
    await box.press("Enter");
    await expect(page.getByText("Derinlik önemli", { exact: true })).toBeVisible();
    await expect(box).toBeFocused();
    // an empty box never sends
    await box.press("Enter");
    await expect(page.locator("[data-role=student]")).toHaveCount(1);
  });
});

test.describe("Kiko listens during the simulation", () => {
  test.use({ serviceWorkers: "block" });

  // default API for every test here: instant answers (a test may add a slower route on top)
  test.beforeEach(async ({ page }) => {
    await page.route("**/api/twin/**", (r) => r.fulfill({ json: eceTwin }));
    await page.route("**/api/simulation/chat", (r) =>
      r.fulfill({
        json: {
          session_id: "s",
          reply: { role: "kiko", text: "Merhaba kaşif! Benim bir tahminim var ama emin değilim." },
          kiko_mood: "curious",
          turn_index: 0,
          state: "misconception_present",
          performance_type: "independent",
          fallback_used: false,
        },
      }),
    );
  });

  test("he turns toward the box, hears typing, thinks, speaks and settles", async ({ page }) => {
    // answer by hand (service worker blocked) so the thinking state lasts long enough to observe
    const reply = (text: string, state: string) => ({
      session_id: "s",
      reply: { role: "kiko", text },
      kiko_mood: "curious",
      turn_index: 1,
      state,
      performance_type: "independent",
      fallback_used: false,
    });
    await page.route("**/api/twin/**", (r) => r.fulfill({ json: eceTwin }));
    await page.route("**/api/simulation/chat", async (route) => {
      if (route.request().postDataJSON().message === "Başlayalım!") {
        return route.fulfill({ json: reply("Merhaba kaşif! Benim bir tahminim var ama emin değilim.", "misconception_present") });
      }
      await new Promise((r) => setTimeout(r, 1200));
      await route.fulfill({ json: reply("Güzel! Peki derinlik arttıkça ne olur?", "depth_probe") });
    });
    await page.goto(STUDENT.tasks);
    const kiko = page.getByTestId("kiko-presence");
    // Kiko first speaks his opening, then rests
    await expect(kiko).toHaveAttribute("data-mode", "idle", { timeout: 8000 });

    const box = page.getByLabel("Cevabını yaz");
    await box.focus();
    await expect(kiko).toHaveAttribute("data-mode", "listening");
    await box.pressSequentially("Derinlik", { delay: 30 });
    await expect(kiko).toHaveAttribute("data-mode", "hearing");
    // a pause is not an interruption: Kiko keeps listening, he does not prompt
    await expect(kiko).toHaveAttribute("data-mode", "listening", { timeout: 4000 });

    await box.press("Enter");
    await expect(kiko).toHaveAttribute("data-mode", "thinking");
    await expect(kiko).toHaveAttribute("data-mode", /speaking|encouraging|listening/, { timeout: 6000 });
    // the reply is complete and readable once he finished speaking
    await expect(page.locator("[data-role=kiko]").last()).toContainText(/\w+/);
    await expect(kiko).toHaveAttribute("data-mode", "listening", { timeout: 6000 });
  });

  test("with reduced motion the caption still says what Kiko does, nothing moves", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto(STUDENT.tasks);
    await page.getByLabel("Cevabını yaz").focus();
    await expect(page.getByTestId("kiko-presence")).toContainText("Kiko seni dinliyor");
  });
});
