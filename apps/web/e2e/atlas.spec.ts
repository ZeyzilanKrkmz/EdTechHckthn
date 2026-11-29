import { expect, test } from "@playwright/test";
import { eceTwin, mockRecommendations } from "../src/mocks/data";
import { ANSWERS, STUDENT } from "./helpers";

const QUESTION =
  "Geniş ve dar iki tankta su 5 metre yüksekliğinde. Sence iki tankın dibindeki basınç nasıl karşılaştırılır?";

async function answer(page: import("@playwright/test").Page, text: string, kikoCount: number) {
  await page.getByLabel("Cevabını yaz").fill(text);
  await page.getByRole("button", { name: "Yanıtı gönder" }).click();
  await expect(page.locator("[data-role=kiko]")).toHaveCount(kikoCount);
}

test.describe("mission: scenario and state machine", () => {
  test("every text speaks about the two tanks", async ({ page }) => {
    await page.goto(STUDENT.tasks);
    await expect(page.getByRole("heading", { level: 1, name: "Ejderhanı nasıl eğitirsin?" })).toBeVisible();
    await expect(page.getByTestId("mission-question")).toHaveText(QUESTION);
    const opening = await page.locator("[data-role=kiko]").first().innerText();
    expect(opening).toMatch(/iki su tankı/);
    expect(opening).not.toMatch(/baraj/i);
    await expect(page.getByText(/baraj/i)).toHaveCount(0);
  });

  test("the stage is fog until the first answer, then the tanks appear (guess first, then observe)", async ({ page }) => {
    await page.goto(STUDENT.tasks);
    const scene = page.getByTestId("deep-sea-scene");
    // like the real backend, Kiko's opening already moves the state on: the fog must not depend on it
    await expect(page.locator("[data-role=kiko]")).toHaveCount(1);
    await expect(scene).toHaveAttribute("data-stage", "depth_probe");
    await expect(scene).toHaveAttribute("data-fogged", "true");
    await expect(scene).not.toContainText("Dar tank");
    await expect(scene).not.toContainText("Geniş tank");
    await expect(scene.locator(".scene__sub")).toHaveCount(0);

    await answer(page, ANSWERS[0], 2);
    await expect(scene).toHaveAttribute("data-fogged", "false");
    await expect(scene).toContainText("Dar tank");
    await expect(scene).toContainText("Geniş tank");
  });

  test("the stepper and the scene follow the same stage", async ({ page }) => {
    await page.goto(STUDENT.tasks);
    const scene = page.getByTestId("deep-sea-scene");
    const steps = page.getByRole("list", { name: "Keşif yolu" }).getByRole("listitem");

    // the opening turn has already moved the backend state to depth_probe (as the real backend does)
    await expect(page.locator("[data-role=kiko]")).toHaveCount(1);
    await expect(scene).toHaveAttribute("data-stage", "depth_probe");
    await expect(steps.nth(1)).toHaveAttribute("data-state", "current");
    await expect(scene).not.toContainText(/5 m(?!etre)/);
    await expect(scene.locator(".scene__arrows")).toHaveCount(0);

    await answer(page, ANSWERS[0], 2);
    await expect(scene).toHaveAttribute("data-stage", "depth_probe");
    await expect(steps.nth(1)).toHaveAttribute("data-state", "current");
    await expect(scene).toContainText(/5 m(?!etre)/);

    await answer(page, ANSWERS[1], 3);
    await expect(scene).toHaveAttribute("data-stage", "density_transfer");
    await expect(steps.nth(2)).toHaveAttribute("data-state", "current");
    await expect(scene.locator(".scene__arrows").first()).toBeAttached();
    await expect(scene).not.toContainText("birim");
    await expect(page.getByTestId("comparison")).toHaveCount(0);

    await answer(page, ANSWERS[2], 4);
    await expect(scene).toHaveAttribute("data-stage", "ready_to_evaluate");
    await expect(steps.nth(3)).toHaveAttribute("data-state", "current");
    await expect(page.getByTestId("comparison")).toBeVisible();
    // the comparison shows bars, it does not write the conclusion
    await expect(page.getByTestId("comparison")).not.toContainText(/daha riskli|doğru cevap/i);
  });

  test("the density step shows a fresh and a salt tank at once, numbers come one step later", async ({ page }) => {
    await page.goto(STUDENT.tasks);
    await answer(page, ANSWERS[0], 2);
    await answer(page, ANSWERS[1], 3);

    const scene = page.getByTestId("deep-sea-scene");
    await expect(scene).toContainText("Tatlı su");
    await expect(scene).toContainText("Tuzlu su");
    await expect(scene.locator(".scene__salt").first()).toBeAttached();
    await expect(page.getByTestId("readout")).not.toContainText("birim");

    await answer(page, ANSWERS[2], 4);
    await expect(page.getByTestId("readout")).toContainText("5,0 birim");
    await expect(page.getByTestId("readout")).toContainText("5,2 birim");
    // the bars name the water too: no one can read "narrow = more" as a shape effect
    await expect(page.getByTestId("comparison")).toContainText("Dar tank · tuzlu su");
    await expect(page.getByTestId("comparison")).toContainText("Geniş tank · tatlı su");
  });

  test("the model is labelled as relative", async ({ page }) => {
    await page.goto(STUDENT.tasks);
    await expect(page.getByText("Göreli model: sayılar mutlak değil, yalnız karşılaştırma içindir.")).toBeVisible();
    await expect(page.getByText(/orantılı/)).toHaveCount(0);
  });

  test("evidence is created only when the student asks, then the scene calms down", async ({ page }) => {
    await page.goto(STUDENT.tasks);
    await answer(page, ANSWERS[0], 2);
    await answer(page, ANSWERS[1], 3);
    await answer(page, ANSWERS[2], 4);

    const button = page.getByTestId("evaluate-button");
    await expect(button).toBeVisible();
    await expect(page.getByLabel("Cevabını yaz")).toHaveCount(0);
    await page.waitForTimeout(800);
    await expect(page.getByTestId("mission-complete")).toHaveCount(0);

    await button.click();
    await expect(page.getByTestId("mission-complete")).toBeVisible();
    await expect(page.getByTestId("deep-sea-scene")).toHaveAttribute("data-stage", "completed");
    await expect(page.locator(".scene--calm")).toHaveCount(1);
    // the success card stays visible while the twin refreshes in the background
    await page.waitForTimeout(600);
    await expect(page.getByTestId("mission-complete")).toBeVisible();
  });
});

test.describe("sentence starters", () => {
  test("only fill the box: focus moves there and nothing is sent", async ({ page }) => {
    const chatRequests: string[] = [];
    // the mission-start request is Kiko's opening; only student messages count here
    page.on(
      "request",
      (r) =>
        r.url().includes("/api/simulation/chat") &&
        r.postDataJSON()?.message !== "Başlayalım!" &&
        chatRequests.push(r.method()),
    );
    await page.goto(STUDENT.tasks);

    await page.getByRole("button", { name: "Bence ... çünkü ..." }).click();
    const box = page.getByLabel("Cevabını yaz");
    await expect(box).toHaveValue("Bence ... çünkü ...");
    await expect(box).toBeFocused();
    await expect(page.getByTestId("starters-note")).toHaveText(
      "Başlatıcılar yalnızca metin alanını doldurur; yanıt sen göndermeden paylaşılmaz.",
    );
    await page.waitForTimeout(500);
    expect(chatRequests).toEqual([]);
    await expect(page.locator("[data-role=student]")).toHaveCount(0);

    // the student finishes the sentence and sends it
    await box.fill("Bence derinlik önemli çünkü yükseklik belirler");
    await page.getByRole("button", { name: "Yanıtı gönder" }).click();
    await expect(page.locator("[data-role=student]")).toHaveCount(1);
  });
});

test.describe("Kiko's mood is live", () => {
  test.describe("on a failing API", () => {
    test.use({ serviceWorkers: "block" });

    test("concerned on an error, and the student's text is kept", async ({ page }) => {
      await page.route("**/api/twin/**", (r) => r.fulfill({ json: eceTwin }));
      await page.route("**/api/simulation/chat", (r) => r.abort("failed"));
      await page.goto(STUDENT.tasks);
      const mood = page.getByTestId("mission-mood");
      const sidebar = page.getByTestId("kiko-mascot");
      await expect(mood).toHaveAttribute("data-mood", "curious");
      await expect(sidebar).toHaveAttribute("data-mood", "curious");

      await page.getByLabel("Cevabını yaz").fill("Derinlik önemli");
      await page.getByRole("button", { name: "Yanıtı gönder" }).click();
      await expect(page.getByRole("alert")).toBeVisible();
      await expect(mood).toHaveAttribute("data-mood", "concerned");
      await expect(sidebar).toHaveAttribute("data-mood", "concerned");
      await expect(page.getByText("Derinlik önemli", { exact: true })).toBeVisible();
    });
  });

  test("happy at the end of a real run", async ({ page }) => {
    await page.goto(STUDENT.tasks);
    for (const [i, a] of ANSWERS.entries()) await answer(page, a, i + 2);
    await page.getByTestId("evaluate-button").click();
    await expect(page.getByTestId("mission-mood")).toHaveAttribute("data-mood", "happy");
    await expect(page.getByTestId("kiko-mascot")).toHaveAttribute("data-mood", "happy");
  });
});

test.describe("galaxy map", () => {
  test("is a real map: viewBox, seven nodes, Baros active, locked planets say Kilitli", async ({ page }) => {
    await page.goto(STUDENT.universe);
    const svg = page.locator("svg.galaxy__svg");
    await expect(svg).toHaveAttribute("viewBox", "0 0 960 330");
    await expect(page.getByTestId(/^gnode-/)).toHaveCount(7);
    await expect(page.getByTestId("gnode-baros")).toContainText("Aktif rota");
    await expect(page.getByTestId("gnode-kimara")).toContainText("Kilitli");
    await expect(page.getByTestId("galaxy-info")).toHaveAttribute("data-planet", "baros");
  });

  test("works with mouse and keyboard (Tab, Enter, Space)", async ({ page }) => {
    await page.goto(STUDENT.universe);
    const info = page.getByTestId("galaxy-info");

    await page.getByTestId("gnode-mekano").click();
    await expect(info).toHaveAttribute("data-planet", "mekano");
    await expect(info).toContainText("Dişli yörüngeleri");
    await expect(info.getByRole("link")).toHaveCount(0);

    await page.getByTestId("gnode-enerya").focus();
    await expect(info).toHaveAttribute("data-planet", "enerya");

    await page.getByTestId("gnode-voltara").focus();
    await page.keyboard.press("Enter");
    await expect(page.getByTestId("gnode-voltara")).toHaveAttribute("aria-pressed", "true");
    await expect(info).toContainText("Elektrik ve manyetik arklar");

    await page.getByTestId("gnode-genya").focus();
    await page.keyboard.press("Space");
    await expect(info).toContainText("Çift sarmal ve hücresel yapı");
    await expect(page).toHaveURL(/#\/ogrenci\/evren$/);
  });

  test("Baros leads to the mission, locked planets open no route", async ({ page }) => {
    await page.goto(STUDENT.universe);
    await page.getByTestId("gnode-klimya").click();
    await expect(page.getByTestId("galaxy-info")).toContainText("Kilitli: önceki gezegenin kapısı");
    await expect(page).toHaveURL(/#\/ogrenci\/evren$/);

    await page.getByTestId("gnode-baros").click();
    await page.getByRole("link", { name: "Rotaya gir" }).click();
    await expect(page).toHaveURL(/#\/ogrenci\/gorevlerim$/);
  });

  test("on a phone the route turns vertical and nothing scrolls sideways", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 800 });
    await page.goto(STUDENT.universe);
    await expect(page.locator(".galaxy__scroll")).toHaveCount(0);
    await expect(page.getByTestId(/^gnode-/)).toHaveCount(7);
    await page.getByTestId("gnode-baros").click();
    await expect(page.getByTestId("galaxy-info")).toHaveAttribute("data-planet", "baros");
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  });

  test("planet artworks are code-based SVG: no images are loaded for them", async ({ page }) => {
    const images: string[] = [];
    page.on("request", (r) => r.resourceType() === "image" && images.push(r.url()));
    await page.goto(STUDENT.universe);
    await expect(page.getByTestId(/^gnode-/)).toHaveCount(7);
    expect(images.filter((u) => /planet|gezegen/i.test(u))).toEqual([]);
  });
});

test.describe("split stage", () => {
  test("desktop: Kiko on the left, the scene on the right", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto(STUDENT.tasks);
    const scene = await page.getByTestId("deep-sea-scene").boundingBox();
    const chat = await page.locator(".guidance").boundingBox();
    expect(scene && chat && chat.x + chat.width <= scene.x + 1).toBe(true);
  });

  test("phone: Kiko and the answer box come first, the scene below them", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 800 });
    await page.goto(STUDENT.tasks);
    const scene = await page.getByTestId("deep-sea-scene").boundingBox();
    const chat = await page.locator(".guidance").boundingBox();
    expect(scene && chat && chat.y + chat.height <= scene.y + 1).toBe(true);
  });
});

test.describe("tactile buttons", () => {
  test("are approximately 44px tall and keep subtle elevation", async ({ page }) => {
    await page.goto(STUDENT.home);
    const button = page.locator(".tactile").first();
    await expect(button).toBeVisible();
    const box = await button.boundingBox();
    expect(box?.height ?? 0).toBeGreaterThanOrEqual(43.9);
    expect(await button.evaluate((el) => getComputedStyle(el).boxShadow)).not.toBe("none");
  });

  test("do not move with reduced motion", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto(STUDENT.home);
    const button = page.locator(".tactile").first();
    await button.hover();
    await page.waitForTimeout(300);
    const transform = await button.evaluate((el) => getComputedStyle(el).transform);
    expect(transform === "none" || transform === "matrix(1, 0, 0, 1, 0, 0)").toBe(true);
  });

  test("a disabled one has no elevation", async ({ page }) => {
    await page.goto(STUDENT.tasks);
    const send = page.getByRole("button", { name: "Yanıtı gönder" });
    await expect(send).toBeDisabled();
    expect(await send.evaluate((el) => getComputedStyle(el).boxShadow)).toBe("none");
  });
});

test.describe("recommendation states", () => {
  test.use({ serviceWorkers: "block" });

  test("error shows a tactile retry that recovers", async ({ page }) => {
    let fail = true;
    await page.route("**/api/twin/**", (r) => r.fulfill({ json: eceTwin }));
    await page.route("**/api/recommend", (r) =>
      fail
        ? r.fulfill({ status: 500, body: "{}" })
        : r.fulfill({ json: { student_id: "stu_ece_8a", topic: "sivi_basinci", recommendations: mockRecommendations } }),
    );
    await page.goto(STUDENT.recommended);
    await expect(page.getByTestId("recs-error")).toBeVisible();
    await expect(page.locator(".tactile", { hasText: "Tekrar dene" })).toBeVisible();
    fail = false;
    await page.getByRole("button", { name: "Tekrar dene" }).click();
    await expect(page.getByTestId(/^content-cnt/).first()).toBeVisible();
    await expect(page.getByTestId("recs-error")).toHaveCount(0);
  });

  test("a loading state shows while recommendations are on the way", async ({ page }) => {
    await page.route("**/api/twin/**", (r) => r.fulfill({ json: eceTwin }));
    await page.route("**/api/recommend", async (r) => {
      await new Promise((res) => setTimeout(res, 900));
      await r.fulfill({ json: { student_id: "stu_ece_8a", topic: "sivi_basinci", recommendations: mockRecommendations } });
    });
    await page.goto(STUDENT.recommended);
    await expect(page.getByText("Öneriler hazırlanıyor...")).toBeVisible();
    await expect(page.getByTestId(/^content-cnt/).first()).toBeVisible();
  });
});
