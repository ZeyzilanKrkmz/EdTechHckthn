import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const widths = [360, 768, 1440];

for (const width of widths) {
  test(`no horizontal overflow at ${width}px, both views`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    await page.goto("/");
    await expect(page.getByText("Merhaba Ece!")).toBeVisible();
    for (const view of ["Öğrenci", "Öğretmen"]) {
      await page.getByRole("button", { name: view }).click();
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth - window.innerWidth,
      );
      expect(overflow).toBeLessThanOrEqual(0);
    }
  });
}

test("student view loads Ece from mock data without backend", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Bağımsız skor: 35")).toBeVisible();
});

test("usable with reduced motion", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByRole("button", { name: "Öğretmen" }).click();
  await expect(page.getByText("Öğretmen paneli")).toBeVisible();
});

test.describe("API failure", () => {
  test.use({ serviceWorkers: "block" });

  test("shows error and retry when API fails", async ({ page }) => {
  await page.route("**/api/twin/**", (r) => r.fulfill({ status: 500, body: "{}" }));
  await page.goto("/");
  await expect(page.getByRole("button", { name: "Tekrar dene" })).toBeVisible();
  });
});

for (const view of ["Öğrenci", "Öğretmen"]) {
  test(`axe: no violations in ${view} view`, async ({ page }) => {
    await page.goto("/");
    await page.getByRole("button", { name: view }).click();
    await expect(page.getByRole("heading", { level: 2 }).first()).toBeVisible();
    const results = await new AxeBuilder({ page }).analyze();
    expect(results.violations).toEqual([]);
  });
}

test("no browser console errors on load", async ({ page }) => {
  const errors: string[] = [];
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  await expect(page.getByText("Merhaba Ece!")).toBeVisible();
  expect(errors).toEqual([]);
});

test.describe("Baros map", () => {
  test.use({ serviceWorkers: "block" });

  test("fog lifts on Derin Deniz after mastery", async ({ page }) => {
    const { eceTwin } = await import("../src/mocks/data");
    const mastered = {
      ...eceTwin,
      topic_mastery: {
        sivi_basinci: { ...eceTwin.topic_mastery.sivi_basinci, status: "mastered" },
      },
    };
    await page.route("**/api/twin/**", (r) => r.fulfill({ json: mastered }));
    await page.goto("/");
    await expect(page.getByTestId("zone-derin_deniz_ussu")).toHaveAttribute("data-status", "mastered");
    await expect(page.getByTestId("fog-derin_deniz_ussu")).toHaveCount(0);
  });

});

test("Baros initial state is derived from the mock twin", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByTestId("zone-bataklik_gecidi")).toHaveAttribute("data-status", "mastered");
  await expect(page.getByTestId("zone-derin_deniz_ussu")).toHaveAttribute("data-status", "needs_simulation");
  await expect(page.getByTestId("fog-derin_deniz_ussu")).toHaveCount(1);
  await expect(page.getByTestId("zone-zirve_kampi")).toHaveAttribute("data-status", "locked_foggy");
});

for (const mood of ["curious", "thinking", "happy", "concerned"]) {
  test.describe(`Kiko mood ${mood}`, () => {
    test.use({ serviceWorkers: "block" });

    test(`mood comes from the API contract: ${mood}`, async ({ page }) => {
      const { eceTwin } = await import("../src/mocks/data");
      await page.route("**/api/twin/**", (r) =>
        r.fulfill({ json: { ...eceTwin, kiko_state: { ...eceTwin.kiko_state, mood } } }),
      );
      await page.goto("/");
      await expect(page.getByTestId("kiko-mascot")).toHaveAttribute("data-mood", mood);
    });
  });
}
