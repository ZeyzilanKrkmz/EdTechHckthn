import { expect, test, type Page } from "@playwright/test";
import { STUDENT, TEACHER, teacherNav } from "./helpers";

/**
 * Runs against the real API (see playwright.live.config.ts). It asserts the contract v2 shape and
 * the real conversation flow, never the fixed texts of the MSW mock. Kiko's real state machine
 * needs more than three turns, so the helper keeps answering until the evaluate button appears.
 */
const STUDENT_ID = "stu_ece_8a";
const API = process.env.E2E_API_URL ?? "http://127.0.0.1:8765";

// Same sentences as the demo flow in tests/ai/test_api_wiring.py (DEMO); the rest are fallbacks.
const ANSWERS = [
  "Derinlik aynı olduğu için basınç aynı.",
  "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek.",
  "Tuzlu su daha yoğun olduğu için dipteki basınç daha büyük olur, çünkü basınç derinlik ve yoğunlukla artar",
  "Kap genişliği önemli değil, aynı derinlikte basınç eşittir; yoğunluk ve derinlik belirler",
  "Yani basınç derinlik çarpı yoğunluk ile orantılıdır, kabın şekline bağlı değildir",
];

function watchProblems(page: Page): string[] {
  const problems: string[] = [];
  page.on("console", (m) => m.type() === "error" && problems.push(`console: ${m.text()}`));
  page.on("pageerror", (e) => problems.push(`pageerror: ${e.message}`));
  page.on("response", (r) => r.url().startsWith(API) && r.status() >= 400 && problems.push(`http ${r.status()} ${r.url()}`));
  return problems;
}

/** Answers until Kiko lets the student ask for the evaluation, then evaluates. */
async function chatUntilEvaluated(page: Page): Promise<void> {
  await page.goto(STUDENT.tasks);
  const evaluate = page.getByTestId("evaluate-button");
  // Kiko opens the conversation on its own; count replies only after that message arrived.
  await expect(page.locator("[data-role=kiko]")).toHaveCount(1, { timeout: 15000 });
  for (const answer of ANSWERS) {
    if (await evaluate.isVisible()) break;
    const before = await page.locator("[data-role=kiko]").count();
    await page.getByLabel("Cevabını yaz").fill(answer);
    await page.getByRole("button", { name: "Yanıtı gönder" }).click();
    await expect(page.locator("[data-role=kiko]")).toHaveCount(before + 1, { timeout: 15000 });
  }
  await expect(evaluate).toBeVisible();
  await evaluate.click();
  await expect(page.getByTestId("mission-complete")).toBeVisible({ timeout: 15000 });
}

test.beforeEach(async ({ request }) => {
  const res = await request.post(`${API}/api/demo/reset?student_id=${STUDENT_ID}`);
  expect(res.ok()).toBe(true);
});

test.describe("contract v2 against the real API", () => {
  test("health reports a contract 2.x and a working API", async ({ request }) => {
    const body = await (await request.get(`${API}/api/health`)).json();
    expect(body.contract_version).toMatch(/^2[.]/);
    expect(body.components.api).toBe("ok");
  });

  test("the twin has no learning_profile and recommendations have no duration_min", async ({ request }) => {
    const twin = await (await request.get(`${API}/api/twin/${STUDENT_ID}`)).json();
    expect(twin).not.toHaveProperty("learning_profile");
    const rec = await (
      await request.post(`${API}/api/recommend`, { data: { student_id: STUDENT_ID, topic: "sivi_basinci" } })
    ).json();
    expect(rec.recommendations.length).toBeGreaterThan(0);
    for (const r of rec.recommendations) {
      expect(r.content).not.toHaveProperty("duration_min");
      for (const s of r.matched_signals) {
        expect(["base", "misconception_match", "difficulty_fit", "active_format"]).toContain(s.signal);
      }
    }
  });
});

test.describe("student screens on real data", () => {
  test("home, universe, recommendations and guide render without errors", async ({ page }) => {
    const problems = watchProblems(page);
    await page.goto(STUDENT.home);
    await expect(page.getByRole("heading", { level: 1 })).toContainText("Ece");
    await page.goto(STUDENT.universe);
    await expect(page.getByRole("heading", { level: 1, name: "Evren" })).toBeVisible();
    await page.goto(STUDENT.recommended);
    const cards = page.getByTestId(/^content-cnt_/);
    await expect(cards.first()).toBeVisible();
    expect(await cards.count()).toBeLessThanOrEqual(3);
    await page.goto(STUDENT.guide);
    await expect(page.getByRole("heading", { name: "1. Bak ve incele" })).toBeVisible();
    expect(problems).toEqual([]);
  });
});

test.describe("the whole task on the real backend", () => {
  test("student finishes the chat, the evidence reaches the teacher", async ({ page }) => {
    const problems = watchProblems(page);
    await chatUntilEvaluated(page);

    await page.goto(TEACHER.evidence);
    await expect(page.getByRole("heading", { level: 1, name: "Öğrenme Kanıtları" })).toBeVisible();
    await expect(page.getByTestId(/^evidence-ev_/).first()).toBeVisible();

    await page.goto(TEACHER.overview);
    await expect(teacherNav(page).getByRole("link", { name: "Genel Bakış" })).toHaveAttribute("aria-current", "page");
    expect(problems).toEqual([]);
  });

  test("teacher pages: read-only profile, content review, demo", async ({ page }) => {
    const problems = watchProblems(page);
    await page.goto(TEACHER.profiles);
    await expect(page.getByRole("heading", { name: /Ece · mevcut profil/ })).toBeVisible();
    await expect(page.getByRole("textbox")).toHaveCount(0);
    await page.goto(TEACHER.content);
    await expect(page.getByTestId(/^review-cnt_/).first()).toBeVisible();
    await page.goto(TEACHER.demo);
    await expect(page.getByRole("heading", { level: 1, name: "Demo Ayarları" })).toBeVisible();
    expect(problems).toEqual([]);
  });
  test("class analysis: the menu item is always there; without teacher AI endpoints the page says so and does not crash", async ({ page }) => {
    const crashes: string[] = [];
    page.on("pageerror", (e) => crashes.push(e.message));
    await page.goto(TEACHER.overview);
    await teacherNav(page).getByRole("link", { name: "Sınıf Analizi" }).click();
    await expect(page.getByText(/Sınıf analizi alınamadı|Sınıf Analizi/).first()).toBeVisible({ timeout: 15000 });
    expect(crashes).toEqual([]);
  });
});
