import { expect, test, type Page } from "@playwright/test";
import { STUDENT, TEACHER, completeChat, studentNav, teacherNav } from "./helpers";

/** Finishes the guided path for the first recommended content through the UI. */
async function completeGuidedPath(page: Page) {
  await page.goto(STUDENT.guide);
  await expect(page.getByTestId("guide-step-look")).toBeVisible();
  await page.getByRole("button", { name: "İncelemeyi bitirdim" }).click();

  await expect(page.getByTestId("guide-step-idea")).toBeVisible();
  await page.getByLabel("Kendi cümlenle yaz").fill("Basınç derinliğe bağlı olmalı");
  await page.getByRole("button", { name: "Fikrimi kaydet" }).click();

  await expect(page.getByTestId("guide-step-check")).toBeVisible();
  await page.getByRole("radio", { name: "İkisinde de aynı" }).check();
  await page.getByRole("button", { name: "Cevabı kontrol et" }).click();
  await expect(page.getByTestId("guide-complete")).toBeVisible();
}

test.describe("universe map", () => {
  test("shows every unit as a planet, only Baros is open, Kiko stands on it", async ({ page }) => {
    await page.goto(STUDENT.universe);
    await expect(page.getByTestId(/^gnode-/)).toHaveCount(7);
    const info = page.getByTestId("galaxy-info");
    await expect(page.getByTestId("gnode-baros")).toHaveAttribute("data-status", "current");
    await expect(info).toContainText("Basınç");
    await expect(info).toContainText("Kiko burada");
    await expect(info.getByRole("link")).toHaveCount(2);

    for (const id of ["kimara", "mekano", "enerya", "voltara", "klimya", "genya"]) {
      await page.getByTestId(`gnode-${id}`).click();
      await expect(page.getByTestId(`gnode-${id}`)).toHaveAttribute("data-status", "locked");
      await expect(info).toContainText("Kilitli");
      await expect(info.getByRole("link")).toHaveCount(0);
      await expect(info).not.toContainText("Kiko burada");
    }
  });

  test("opening Baros shows the door, both keys, the chests and the zones", async ({ page }) => {
    await page.goto(STUDENT.universe);
    await page.getByTestId("gnode-baros").click();
    await page.getByRole("link", { name: "Rotayı incele" }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Baros Gezegeni" })).toBeVisible();

    await expect(page.getByTestId("door-panel")).toContainText("Kapı kilitli");
    await expect(page.getByTestId("seal").first()).toHaveAttribute("data-seal", "none");
    await expect(page.getByTestId("key-guide")).toContainText("Rehber anahtarı");
    await expect(page.getByTestId("key-proof")).toContainText("Kanıt anahtarı");

    await expect(page.getByTestId("chest-derin_deniz")).toHaveAttribute("data-state", "ready");
    for (const id of ["bataklik", "gol", "zirve"]) {
      const chest = page.getByTestId(`chest-${id}`);
      await expect(chest).toHaveAttribute("data-state", "soon");
      await expect(chest).toContainText("Önizleme · yakında");
    }
    await expect(page.getByTestId("zone-derin_deniz_ussu")).toBeVisible();
  });
});

test.describe("guide key (assisted path)", () => {
  test("three guided steps open the door with a SILVER seal, the road waits for the teacher (K-016)", async ({ page }) => {
    await page.goto(STUDENT.planet);
    await page.getByRole("link", { name: "Rehberli yolu başlat" }).click();
    await completeGuidedPath(page);
    await expect(page.getByTestId("guide-complete")).toContainText("gümüş mührü");

    await page.getByRole("link", { name: "Gezegene dön" }).click();
    await expect(page.getByTestId("seal").first()).toHaveAttribute("data-seal", "silver");
    await expect(page.getByTestId("door-panel")).toContainText("Kapı açıldı");
    await expect(page.getByTestId("key-guide")).toHaveAttribute("data-earned", "true");
    await expect(page.getByTestId("key-proof")).toHaveAttribute("data-earned", "false");
    await expect(page.getByTestId("next-planet")).toContainText("Kimara");
    await expect(page.getByTestId("next-planet")).toContainText("öğretmenin bu konuyu onaylamasından sonra");

    await studentNav(page).getByRole("link", { name: "Evren" }).click();
    await expect(page.getByTestId("gnode-baros")).toHaveAttribute("data-status", "cleared");
    await expect(page.getByTestId("gnode-kimara")).toHaveAttribute("data-status", "locked");
    await page.getByTestId("gnode-kimara").click();
    await expect(page.getByTestId("galaxy-info")).not.toContainText("Yolu açıldı");
  });

  test("guidance never raises the independent score", async ({ page }) => {
    await completeGuidedPath(page);
    await studentNav(page).getByRole("link", { name: "Ana Sayfa" }).click();
    await expect(page.getByTestId("bar-independent")).toContainText("35/100");
    // the Deep Sea chest stays closed: only a validated simulation opens it
    await page.goto(STUDENT.planet);
    await expect(page.getByTestId("chest-derin_deniz")).toHaveAttribute("data-state", "ready");
  });

  test("a wrong mini answer gives a hint, not a penalty, and can be retried", async ({ page }) => {
    await page.goto(STUDENT.guide);
    await page.getByRole("button", { name: "İncelemeyi bitirdim" }).click();
    await page.getByLabel("Kendi cümlenle yaz").fill("Bence kabın şekli önemli");
    await page.getByRole("button", { name: "Fikrimi kaydet" }).click();
    await page.getByRole("radio", { name: "Geniş kapta daha büyük" }).check();
    await page.getByRole("button", { name: "Cevabı kontrol et" }).click();
    await expect(page.getByTestId("guide-hint")).toContainText("ipucu");
    await expect(page.getByTestId("guide-complete")).toHaveCount(0);
    await page.getByRole("radio", { name: "İkisinde de aynı" }).check();
    await page.getByRole("button", { name: "Cevabı kontrol et" }).click();
    await expect(page.getByTestId("guide-complete")).toBeVisible();
  });

  test("the idea step needs a real sentence", async ({ page }) => {
    await page.goto(STUDENT.guide);
    await page.getByRole("button", { name: "İncelemeyi bitirdim" }).click();
    const save = page.getByRole("button", { name: "Fikrimi kaydet" });
    await expect(save).toBeDisabled();
    await page.getByLabel("Kendi cümlenle yaz").fill("kısa");
    await expect(save).toBeDisabled();
  });

  test("progress survives a reload", async ({ page }) => {
    await page.goto(STUDENT.guide);
    await page.getByRole("button", { name: "İncelemeyi bitirdim" }).click();
    await expect(page.getByTestId("guide-step-idea")).toBeVisible();
    await page.reload();
    await expect(page.getByTestId("guide-step-idea")).toBeVisible();
  });
});

test.describe("proof key (independent path)", () => {
  test("solving the simulation opens the chest, gives a GOLD seal and a discovery card", async ({ page }) => {
    await completeChat(page);
    await expect(page.getByTestId("door-opened")).toContainText("altın mührü");
    await expect(page.getByTestId("found-card")).toContainText("Basınç kaba değil, derinliğe bağlıdır");

    await page.getByRole("link", { name: "Haritaya dön" }).click();
    await page.goto(STUDENT.planet);
    await expect(page.getByTestId("seal").first()).toHaveAttribute("data-seal", "gold");
    await expect(page.getByTestId("chest-derin_deniz")).toHaveAttribute("data-state", "opened");
    await expect(page.getByTestId("card-derin_deniz")).toContainText("derinlik");
    await expect(page.getByTestId("key-proof")).toHaveAttribute("data-earned", "true");

    await studentNav(page).getByRole("link", { name: "Koleksiyonum" }).click();
    await expect(page.getByTestId("discovery-derin_deniz")).toBeVisible();
    await expect(page.getByTestId("seal-baros")).toContainText("Altın mühür");
  });

  test("a silver seal upgrades to gold after the simulation", async ({ page }) => {
    await completeGuidedPath(page);
    await completeChat(page);
    await page.goto(STUDENT.planet);
    await expect(page.getByTestId("seal").first()).toHaveAttribute("data-seal", "gold");
    await expect(page.getByTestId("key-guide")).toHaveAttribute("data-earned", "true");
    await expect(page.getByTestId("key-proof")).toHaveAttribute("data-earned", "true");
  });

  test("the collection is empty before any chest is opened", async ({ page }) => {
    await page.goto(STUDENT.badges);
    await expect(page.getByTestId("no-cards")).toBeVisible();
    await expect(page.getByTestId("seal-baros")).toContainText("Mühür yok");
  });
});

test.describe("demo reset", () => {
  test("clears the guided progress too", async ({ page }) => {
    await completeGuidedPath(page);
    await page.getByRole("link", { name: /Öğretmen portalına geç/ }).click();
    await teacherNav(page).getByRole("link", { name: "Demo Ayarları" }).click();
    await page.getByRole("button", { name: "Demoyu sıfırlamayı başlat" }).click();
    await expect(page.getByRole("alertdialog")).toBeVisible();
    await page.getByRole("button", { name: "Demoyu şimdi sıfırla" }).click();
    await expect(page.getByText("Demo başlangıç durumuna döndü.")).toBeVisible();

    await page.goto(STUDENT.planet);
    await expect(page.getByTestId("seal").first()).toHaveAttribute("data-seal", "none");
    await expect(page.getByTestId("key-guide")).toHaveAttribute("data-earned", "false");
  });

  test("the teacher can still see that the independent score did not move", async ({ page }) => {
    await completeGuidedPath(page);
    await page.getByRole("link", { name: /Öğretmen portalına geç/ }).click();
    await page.goto(TEACHER.overview);
    await expect(page.getByTestId("score-independent")).toContainText("35");
  });
});
