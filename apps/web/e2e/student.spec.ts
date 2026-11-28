import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test("recommendation card shows why, signals, duration, format, source and task label", async ({ page }) => {
  await page.goto("/");
  const card = page.getByTestId("content-cnt_sivi_04");
  await expect(card.getByRole("heading", { name: "Neden bu içerik?" })).toBeVisible();
  await expect(card.getByText("Kap şekli yanılgısını deneyle görünür kılar.")).toBeVisible();
  await expect(card.getByText("4 dk")).toBeVisible();
  await expect(card.getByText("Etkileşimli simülasyon")).toBeVisible();
  await expect(card.getByText("Kaynak: Fenigma")).toBeVisible();
  await expect(card.getByText("Yanılgınla eşleşiyor")).toBeVisible();
  await expect(card.getByText("Destekli görev")).toBeVisible();
});

test("Ece completes the Deep Sea chat with the mock API", async ({ page }) => {
  const errors: string[] = [];
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  await expect(page.getByTestId("task-label")).toHaveText("Bağımsız görev");
  const input = page.getByLabel("Cevabını yaz");
  const answers = ["Kap şekli önemli", "Derinlik arttıkça basınç artar", "Yoğunluk büyükse basınç artar"];
  for (const a of answers) {
    await input.fill(a);
    await page.getByRole("button", { name: "Gönder" }).click();
    await expect(page.getByText(a)).toBeVisible();
  }
  await expect(page.getByText(/Kanıtın öğretmenine gönderildi/)).toBeVisible();
  await expect(page.getByTestId("kiko-mascot")).toHaveAttribute("data-mood", "happy");
  await expect(page.locator("[data-role=student]")).toHaveCount(3);
  // student side updates without a reload: 35 -> 70 and the Deep Sea fog lifts
  await expect(page.getByText("Bağımsız skor: 70")).toBeVisible();
  await expect(page.getByTestId("zone-derin_deniz_ussu")).toHaveAttribute("data-status", "mastered");
  await expect(page.getByTestId("fog-derin_deniz_ussu")).toHaveCount(0);

  // teacher sees the new evidence card without a page reload
  await page.getByRole("button", { name: "Öğretmen" }).click();
  const card = page.locator("[data-testid^=evidence-ev_]");
  await expect(card).toHaveCount(1);
  await expect(card.getByText(/Yoğunluk büyükse basınç artar/)).toBeVisible();
  await expect(card.getByText("Yapay zekâ çıkarımı (öneri)")).toBeVisible();
  await expect(page.getByTestId("score-independent")).toContainText("70");
  await expect(page.getByTestId("score-assisted")).toContainText("70");
  expect(errors).toEqual([]);
});

test("demo reset restores Ece's initial state", async ({ page }) => {
  await page.goto("/");
  for (const a of ["Kap şekli önemli", "Derinlik", "Yoğunluk"]) {
    await page.getByLabel("Cevabını yaz").fill(a);
    await page.getByRole("button", { name: "Gönder" }).click();
    await expect(page.getByText(a, { exact: true })).toBeVisible();
  }
  await expect(page.getByText("Bağımsız skor: 70")).toBeVisible();
  await page.getByRole("button", { name: "Öğretmen" }).click();
  await expect(page.locator("[data-testid^=evidence-ev_]")).toHaveCount(1);
  await page.getByRole("button", { name: "Demoyu sıfırla" }).click();
  await expect(page.getByTestId("evidence-empty")).toBeVisible();
  await expect(page.getByTestId("score-independent")).toContainText("35");
  await page.getByRole("button", { name: "Öğrenci" }).click();
  await expect(page.getByText("Bağımsız skor: 35")).toBeVisible();
  await expect(page.getByTestId("zone-derin_deniz_ussu")).toHaveAttribute("data-status", "needs_simulation");
});

test("teacher panel is empty before any demo and AI notice is visible", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Öğretmen" }).click();
  await expect(page.getByTestId("evidence-empty")).toBeVisible();
  await expect(page.getByTestId("score-independent")).toContainText("35");
  await expect(page.getByTestId("ai-notice")).toContainText("kesin karar değildir");
});

test("axe: teacher panel with an evidence card has no violations", async ({ page }) => {
  await page.goto("/");
  for (const a of ["Kap şekli önemli", "Derinlik", "Yoğunluk"]) {
    await page.getByLabel("Cevabını yaz").fill(a);
    await page.getByRole("button", { name: "Gönder" }).click();
    await expect(page.getByText(a, { exact: true })).toBeVisible();
  }
  await expect(page.getByText("Bağımsız skor: 70")).toBeVisible();
  await page.getByRole("button", { name: "Öğretmen" }).click();
  await expect(page.locator("[data-testid^=evidence-ev_]")).toHaveCount(1);
  const results = await new AxeBuilder({ page }).analyze();
  expect(results.violations).toEqual([]);
});

test.describe("chat resilience", () => {
  test.use({ serviceWorkers: "block" });

  test("a double click sends only one request", async ({ page }) => {
    let calls = 0;
    await page.route("**/api/twin/**", async (r) => {
      const { eceTwin } = await import("../src/mocks/data");
      await r.fulfill({ json: eceTwin });
    });
    await page.route("**/api/recommend", (r) => r.fulfill({ json: { recommendations: [] } }));
    await page.route("**/api/simulation/chat", async (r) => {
      calls += 1;
      await new Promise((res) => setTimeout(res, 400));
      await r.fulfill({
        json: {
          session_id: "s",
          kiko_message: "Devam edelim",
          mood: "curious",
          state: "depth_probe",
          performance_type: "independent",
          fallback_used: true,
        },
      });
    });
    await page.goto("/");
    await page.getByLabel("Cevabını yaz").fill("Kap şekli önemli");
    await page.getByRole("button", { name: "Gönder" }).dblclick();
    await expect(page.getByText("Devam edelim")).toBeVisible();
    expect(calls).toBe(1);
    await expect(page.getByTestId("fallback-badge")).toBeVisible();
  });

  test("on failure the student stays in the task and can retry", async ({ page }) => {
    const { eceTwin } = await import("../src/mocks/data");
    let attempt = 0;
    await page.route("**/api/twin/**", (r) => r.fulfill({ json: eceTwin }));
    await page.route("**/api/recommend", (r) => r.fulfill({ status: 500, body: "{}" }));
    await page.route("**/api/simulation/chat", (r) => {
      attempt += 1;
      if (attempt === 1) return r.abort("failed");
      return r.fulfill({
        json: {
          session_id: "s",
          kiko_message: "Tekrar hoş geldin",
          mood: "curious",
          state: "depth_probe",
          performance_type: "independent",
          fallback_used: false,
        },
      });
    });
    await page.goto("/");
    // recommendation failure must not block the chat
    await expect(page.getByText(/Öneriler şu an alınamadı/)).toBeVisible();
    await page.getByLabel("Cevabını yaz").fill("Derinlik");
    await page.getByRole("button", { name: "Gönder" }).click();
    await expect(page.getByText(/Mesajın gönderilemedi/)).toBeVisible();
    await expect(page.getByTestId("kiko-mascot")).toHaveAttribute("data-mood", "concerned");
    await page.getByRole("button", { name: "Tekrar dene" }).last().click();
    await expect(page.getByText("Tekrar hoş geldin")).toBeVisible();
  });
});

test("axe: student view with cards and chat has no violations", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByTestId("content-cnt_sivi_04")).toBeVisible();
  const results = await new AxeBuilder({ page }).analyze();
  expect(results.violations).toEqual([]);
});

for (const width of [360, 768, 1440]) {
  test(`teacher view has no horizontal overflow at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    await page.goto("/");
    for (const a of ["Kap şekli önemli", "Derinlik", "Yoğunluk"]) {
      await page.getByLabel("Cevabını yaz").fill(a);
      await page.getByRole("button", { name: "Gönder" }).click();
      await expect(page.getByText(a, { exact: true })).toBeVisible();
    }
    await expect(page.getByText("Bağımsız skor: 70")).toBeVisible();
    await page.getByRole("button", { name: "Öğretmen" }).click();
    await expect(page.locator("[data-testid^=evidence-ev_]")).toHaveCount(1);
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - window.innerWidth,
    );
    expect(overflow).toBeLessThanOrEqual(0);
  });

  test(`student view has no horizontal overflow at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    await page.goto("/");
    await expect(page.getByTestId("content-cnt_sivi_04")).toBeVisible();
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - window.innerWidth,
    );
    expect(overflow).toBeLessThanOrEqual(0);
  });
}

test("page does not auto-scroll on load (chat log must not steal scroll)", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByTestId("kiko-mascot")).toBeVisible();
  await page.waitForTimeout(300);
  expect(await page.evaluate(() => window.scrollY)).toBe(0);
});
