import { expect, test, type Page } from "@playwright/test";
import { STUDENT, TEACHER } from "./helpers";

const OUTPUT = "../../artifacts/ui/final";

async function capture(page: Page, path: string, name: string) {
  const errors: string[] = [];
  page.on("console", (message) => message.type() === "error" && errors.push(message.text()));
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto(path);
  await expect(page.getByRole("heading", { level: 1 })).toHaveCount(1);
  await expect(page.getByText(/Yükleniyor|yükleniyor/)).toHaveCount(0);
  await page.screenshot({ path: `${OUTPUT}/${name}.png`, fullPage: true, animations: "disabled" });
  expect(errors, `console errors on ${path}`).toEqual([]);
}

test("captures final 1440 desktop pages", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 1000 });
  const pages: Array<[string, string]> = [
    [STUDENT.home, "student-home-1440"],
    [STUDENT.universe, "student-universe-1440"],
    [STUDENT.tasks, "student-mission-1440"],
    [STUDENT.badges, "student-collection-1440"],
    [STUDENT.recommended, "student-recommendations-1440"],
    [TEACHER.overview, "teacher-overview-1440"],
    [TEACHER.profiles, "teacher-profiles-1440"],
    [TEACHER.evidence, "teacher-evidence-1440"],
    [TEACHER.content, "teacher-content-1440"],
    [TEACHER.demo, "teacher-demo-1440"],
  ];
  for (const [path, name] of pages) await capture(page, path, name);

  await page.goto(TEACHER.demo);
  await page.getByRole("button", { name: "Demoyu sıfırlamayı başlat" }).click();
  await expect(page.getByRole("alertdialog")).toBeVisible();
  await page.screenshot({ path: `${OUTPUT}/teacher-demo-confirm-1440.png`, fullPage: true, animations: "disabled" });
});

test("captures final 390 mobile flows", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const pages: Array<[string, string]> = [
    [STUDENT.home, "student-home-390"],
    [STUDENT.universe, "student-universe-390"],
    [STUDENT.tasks, "student-mission-390"],
    [STUDENT.badges, "student-collection-390"],
    [TEACHER.overview, "teacher-overview-390"],
    [TEACHER.content, "teacher-content-390"],
    [TEACHER.demo, "teacher-demo-390"],
  ];
  for (const [path, name] of pages) await capture(page, path, name);
});
