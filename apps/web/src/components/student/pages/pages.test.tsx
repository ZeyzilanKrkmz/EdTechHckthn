import { cleanup, render, screen } from "@testing-library/react";
import { act } from "react";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import type { StudentTwin } from "../../../api/types";
import { resetGuideProgress } from "../../../features/universe/guideProgress";
import { eceTwin } from "../../../mocks/data";
import { CollectionPage } from "./CollectionPage";
import { HomePage } from "./HomePage";

const mastered = (): StudentTwin => ({
  ...eceTwin,
  topic_mastery: {
    sivi_basinci: { ...eceTwin.topic_mastery.sivi_basinci!, status: "mastered", active_misconceptions: [] },
  },
});

beforeEach(() => {
  window.localStorage.clear();
  act(() => resetGuideProgress());
});
afterEach(cleanup);

describe("HomePage is a focused dashboard", () => {
  it("has one active-mission frame and four section cards", () => {
    const { container } = render(<HomePage twin={eceTwin} />);
    expect(screen.getAllByTestId("active-mission")).toHaveLength(1);
    expect(container.querySelectorAll(".sc")).toHaveLength(4);
    expect(container.querySelectorAll(".ef")).toHaveLength(1);
  });

  it("has exactly one primary action", () => {
    const { container } = render(<HomePage twin={eceTwin} />);
    expect(container.querySelectorAll(".tactile--primary, .ui-btn--primary")).toHaveLength(1);
    expect(screen.getByRole("link", { name: "Göreve devam et" }).getAttribute("href")).toBe("#/ogrenci/gorevlerim");
  });

  it("puts independent, assisted and energy on one evidence rail", () => {
    const { container } = render(<HomePage twin={eceTwin} />);
    expect(container.querySelectorAll(".er__line")).toHaveLength(1);
    expect(screen.getByTestId("bar-independent").textContent).toContain("35/100");
    expect(screen.getByTestId("bar-assisted").textContent).toContain("70/100");
    expect(screen.getByTestId("bar-energy").textContent).toContain("62/100");
  });

  it("shows Kiko's note as a warm accent card and Kiko only there on the page", () => {
    const { container } = render(<HomePage twin={eceTwin} />);
    const rail = screen.getByTestId("kiko-note");
    expect(rail.className).toContain("sc--accent");
    expect(rail.textContent).toMatch(/Cevabı sana söylemem/);
    expect(container.querySelectorAll(".kiko-token")).toHaveLength(1);
  });

  it("lists upcoming discoveries once, with a single preview note", () => {
    render(<HomePage twin={eceTwin} />);
    const upcoming = screen.getByTestId("upcoming");
    expect(upcoming.textContent).toMatch(/Önizleme: bu özellikler henüz açık değil/);
    expect(upcoming.textContent).toMatch(/Günlük seri/);
    expect(upcoming.textContent).toMatch(/Kiko kostümleri/);
    expect(upcoming.textContent?.match(/Önizleme/g)).toHaveLength(1);
  });

  it("shows the three zones of Baros on one spine", () => {
    render(<HomePage twin={eceTwin} />);
    expect(screen.getByTestId("baros-route").textContent).toMatch(/Bataklık Geçidi.*Derin Deniz Üssü.*Zirve Kampı/);
  });

  it("changes its single action when the mission is done", () => {
    render(<HomePage twin={mastered()} />);
    expect(screen.getByRole("link", { name: "Gezegenime git" })).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Görevi tamamladın" })).toBeTruthy();
  });
});

describe("CollectionPage is a display case", () => {
  it("has no card grid and no alert for the empty atlas", () => {
    const { container } = render(<CollectionPage twin={eceTwin} />);
    expect(container.querySelectorAll(".ui-card")).toHaveLength(0);
    expect(screen.queryByRole("alert")).toBeNull();
    expect(screen.queryByRole("status")).toBeNull();
    expect(container.querySelector(".shelf__board")).not.toBeNull();
  });

  it("shows earned, active and locked badges in different slots", () => {
    render(<CollectionPage twin={eceTwin} />);
    expect(screen.getByTestId("badge-bataklik_kasifi").dataset.state).toBe("earned");
    expect(screen.getByTestId("badge-derin_deniz_kasifi").dataset.state).toBe("active");
    expect(screen.getByTestId("badge-zirve_tirmanicisi").dataset.state).toBe("locked");
    expect(screen.getByTestId("badge-zirve_tirmanicisi").textContent).toMatch(/Kilitli: Derin Deniz Kaşifi/);
  });

  it("puts the continue action right under the active slot and nowhere else as primary", () => {
    const { container } = render(<CollectionPage twin={eceTwin} />);
    const active = screen.getByTestId("badge-derin_deniz_kasifi");
    expect(active.querySelector("a.tactile--primary")?.textContent).toBe("Göreve devam et");
    expect(container.querySelectorAll(".tactile--primary")).toHaveLength(1);
  });

  it("explains the empty atlas page and offers a secondary action", () => {
    render(<CollectionPage twin={eceTwin} />);
    const empty = screen.getByTestId("no-cards");
    expect(empty.textContent).toMatch(/İlk keşif kartın, Derin Deniz görevini tamamladığında burada açılacak/);
    expect(empty.querySelector("a.tactile--secondary")?.textContent).toBe("Koleksiyon görevine devam et");
  });

  it("upcoming badges are a numbered catalog after the real ones", () => {
    render(<CollectionPage twin={eceTwin} />);
    expect(screen.getByTestId("badge-soru_avcisi").textContent).toContain("04");
    expect(screen.getByTestId("badge-seri_ustasi").textContent).toContain("05");
  });

  it("fills the slot and the atlas once the chest is opened", () => {
    render(<CollectionPage twin={mastered()} />);
    expect(screen.getByTestId("badge-derin_deniz_kasifi").dataset.state).toBe("earned");
    expect(screen.getByTestId("badge-zirve_tirmanicisi").dataset.state).toBe("active");
    expect(screen.getByTestId("discovery-derin_deniz").textContent).toMatch(/derinliğe bağlıdır/);
    expect(screen.queryByTestId("no-cards")).toBeNull();
  });
});
