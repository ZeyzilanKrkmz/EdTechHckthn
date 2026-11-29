import { expect, test } from "@playwright/test";
import { eceTwin } from "../src/mocks/data";
import { STUDENT, completeChat, studentNav } from "./helpers";

/** What the backend answers to the mission-start request. */
const OPENING = {
  session_id: "s",
  reply: { role: "kiko", text: "Merhaba kaşif! Benim bir tahminim var ama emin değilim." },
  kiko_mood: "curious",
  turn_index: 0,
  state: "misconception_present",
  performance_type: "independent",
  fallback_used: false,
};

test("student recommendation card uses student wording and hides internals", async ({ page }) => {
  await page.goto(STUDENT.recommended);
  const card = page.getByTestId("content-cnt_sivi_04");
  await expect(card.getByRole("heading", { name: "Neden sana önerdik?" })).toBeVisible();
  await expect(card.getByText("Kap şekli yanılgısını deneyle görünür kılar.")).toBeVisible();
  await expect(card.getByText("Dene ve gör")).toBeVisible();
  await expect(card.getByText("Takıldığın konuya uygun")).toBeVisible();
  // the card describes the content only: the task type label belongs to the task, not to a recommendation
  await expect(card.getByText("Destekli görev")).toHaveCount(0);
  // constraints: only short items, at most three, no internal ids or scores
  await expect(page.getByTestId(/^content-/)).toHaveCount(3);
  await expect(page.getByTestId("content-cnt_sivi_07")).toHaveCount(0);
  await expect(card).not.toContainText("cnt_sivi_04");
  await expect(card).not.toContainText("90/100");
});

test("Baros initial state is derived from the mock twin", async ({ page }) => {
  await page.goto(STUDENT.planet);
  await expect(page.getByTestId("zone-bataklik_gecidi")).toHaveAttribute("data-status", "mastered");
  await expect(page.getByTestId("zone-derin_deniz_ussu")).toHaveAttribute("data-status", "needs_simulation");
  await expect(page.getByTestId("fog-derin_deniz_ussu")).toHaveCount(1);
  await expect(page.getByTestId("zone-zirve_kampi")).toHaveAttribute("data-status", "locked_foggy");
});

test("Ece completes the Deep Sea task: scores, fog and evidence update without reload", async ({ page }) => {
  const errors: string[] = [];
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  page.on("pageerror", (e) => errors.push(e.message));

  await page.goto(STUDENT.tasks);
  await expect(page.getByTestId("task-label")).toHaveText("Bağımsız görev");
  await completeChat(page);
  await expect(page.getByTestId("kiko-mascot")).toHaveAttribute("data-mood", "happy");
  await expect(page.locator("[data-role=student]")).toHaveCount(3);

  await studentNav(page).getByRole("link", { name: "Ana Sayfa" }).click();
  await expect(page.getByTestId("bar-independent")).toContainText("70/100");
  await expect(page.getByRole("heading", { name: "Görevi tamamladın" })).toBeVisible();

  await page.goto(STUDENT.planet);
  await expect(page.getByTestId("zone-derin_deniz_ussu")).toHaveAttribute("data-status", "mastered");
  await expect(page.getByTestId("fog-derin_deniz_ussu")).toHaveCount(0);
  await expect(page.getByTestId("zone-zirve_kampi")).toHaveAttribute("data-status", "available");
  expect(errors).toEqual([]);
});

test.describe("Baros with a custom twin", () => {
  test.use({ serviceWorkers: "block" });

  test("fog lifts on Derin Deniz when the twin says mastered", async ({ page }) => {
    const mastered = {
      ...eceTwin,
      topic_mastery: {
        sivi_basinci: { ...eceTwin.topic_mastery.sivi_basinci, status: "mastered" },
      },
    };
    await page.route("**/api/twin/**", (r) => r.fulfill({ json: mastered }));
    await page.goto(STUDENT.planet);
    await expect(page.getByTestId("zone-derin_deniz_ussu")).toHaveAttribute("data-status", "mastered");
    await expect(page.getByTestId("fog-derin_deniz_ussu")).toHaveCount(0);
  });

  test("K-027 a: a mastered twin means the task is done: no new chat, closing card, Tamamlandı", async ({ page }) => {
    const mastered = {
      ...eceTwin,
      topic_mastery: {
        sivi_basinci: { ...eceTwin.topic_mastery.sivi_basinci, status: "mastered", independent_score: 70 },
      },
    };
    const chatRequests: string[] = [];
    page.on("request", (r) => r.url().includes("/api/simulation/chat") && chatRequests.push(r.method()));
    await page.route("**/api/twin/**", (r) => r.fulfill({ json: mastered }));

    await page.goto(STUDENT.tasks);
    await expect(page.getByTestId("mission-complete")).toBeVisible();
    await expect(page.getByTestId("already-done")).toContainText("Tamamlandı");
    await expect(page.getByLabel("Cevabını yaz")).toHaveCount(0);
    await expect(page.locator("[data-role=kiko]")).toHaveCount(0);
    await page.waitForTimeout(500);
    expect(chatRequests).toEqual([]);

    await page.goto(STUDENT.home);
    await expect(page.getByTestId("active-mission").getByText("Tamamlandı")).toBeVisible();
  });
});

for (const mood of ["curious", "thinking", "happy", "concerned"]) {
  test.describe(`Kiko mood ${mood}`, () => {
    test.use({ serviceWorkers: "block" });

    test(`mood comes from the API contract: ${mood}`, async ({ page }) => {
      await page.route("**/api/twin/**", (r) =>
        r.fulfill({ json: { ...eceTwin, kiko_state: { ...eceTwin.kiko_state, mood } } }),
      );
      await page.goto(STUDENT.home);
      await expect(page.getByTestId("kiko-mascot")).toHaveAttribute("data-mood", mood);
    });
  });
}

test.describe("resilience", () => {
  test.use({ serviceWorkers: "block" });

  test("twin failure shows an error with retry", async ({ page }) => {
    await page.route("**/api/twin/**", (r) => r.fulfill({ status: 500, body: "{}" }));
    await page.goto(STUDENT.home);
    await expect(page.getByRole("button", { name: "Tekrar dene" })).toBeVisible();
  });

  test("recommendation failure shows retry and does not break the task tab", async ({ page }) => {
    await page.route("**/api/twin/**", (r) => r.fulfill({ json: eceTwin }));
    await page.route("**/api/recommend", (r) => r.fulfill({ status: 500, body: "{}" }));
    await page.goto(STUDENT.recommended);
    await expect(page.getByText(/Öneriler şu an alınamadı/)).toBeVisible();
    await studentNav(page).getByRole("link", { name: "Görevlerim" }).click();
    await expect(page.getByLabel("Cevabını yaz")).toBeVisible();
  });

  test("a double click sends only one chat request", async ({ page }) => {
    let calls = 0;
    await page.route("**/api/twin/**", (r) => r.fulfill({ json: eceTwin }));
    await page.route("**/api/simulation/chat", async (r) => {
      // the opening request ("Başlayalım!") is not a student message
      if (r.request().postDataJSON().message === "Başlayalım!") return r.fulfill({ json: OPENING });
      calls += 1;
      await new Promise((res) => setTimeout(res, 400));
      await r.fulfill({
        json: {
          session_id: "s",
          reply: { role: "kiko", text: "Devam edelim" },
          kiko_mood: "curious",
          turn_index: 1,
          state: "depth_probe",
          performance_type: "independent",
          fallback_used: true,
        },
      });
    });
    await page.goto(STUDENT.tasks);
    await page.getByLabel("Cevabını yaz").fill("Kap şekli önemli");
    await page.getByRole("button", { name: "Yanıtı gönder" }).dblclick();
    await expect(page.getByText("Devam edelim")).toBeVisible();
    expect(calls).toBe(1);
    await expect(page.getByTestId("fallback-badge")).toBeVisible();
  });

  test("on failure the student stays in the task and can retry", async ({ page }) => {
    let attempt = 0;
    await page.route("**/api/twin/**", (r) => r.fulfill({ json: eceTwin }));
    await page.route("**/api/simulation/chat", (r) => {
      if (r.request().postDataJSON().message === "Başlayalım!") return r.fulfill({ json: OPENING });
      attempt += 1;
      if (attempt === 1) return r.abort("failed");
      return r.fulfill({
        json: {
          session_id: "s",
          reply: { role: "kiko", text: "Tekrar hoş geldin" },
          kiko_mood: "curious",
          turn_index: 1,
          state: "depth_probe",
          performance_type: "independent",
          fallback_used: false,
        },
      });
    });
    await page.goto(STUDENT.tasks);
    await page.getByLabel("Cevabını yaz").fill("Derinlik");
    await page.getByRole("button", { name: "Yanıtı gönder" }).click();
    await expect(page.getByText(/Mesajın gönderilemedi/)).toBeVisible();
    await expect(page.getByTestId("kiko-mascot")).toHaveAttribute("data-mood", "concerned");
    await page.getByRole("button", { name: "Tekrar dene" }).click();
    await expect(page.getByText("Tekrar hoş geldin")).toBeVisible();
  });
});
