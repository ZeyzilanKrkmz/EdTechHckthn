import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { deriveMission } from "../../features/mission/fsm";
import { derivePlanets } from "../../features/universe/state";
import { eceTwin } from "../../mocks/data";
import { DeepSeaPressureScene } from "./DeepSeaPressureScene";
import { GalaxyMap } from "./GalaxyMap";
import { FRESH_AND_SALT, SAME_WATER } from "../../features/mission/pressureModel";
import { PlanetArtwork } from "./PlanetArtwork";
import { PLANET_CATALOG } from "./planetCatalog";
import { TactileButton } from "./TactileButton";

afterEach(cleanup);

describe("planet catalog and artwork", () => {
  it("has seven planets with OKLCH colors only", () => {
    expect(PLANET_CATALOG.map((p) => p.id)).toEqual(["baros", "kimara", "mekano", "enerya", "voltara", "klimya", "genya"]);
    for (const p of PLANET_CATALOG) {
      for (const c of Object.values(p.style)) expect(c).toMatch(/^oklch\(/);
      expect(p.signature.length).toBeGreaterThan(3);
    }
  });

  it("draws a different picture for every planet (code-based SVG, no image files)", () => {
    const drawings = PLANET_CATALOG.map((p) => {
      const { container } = render(<PlanetArtwork id={p.id} />);
      const html = container.innerHTML;
      cleanup();
      return html;
    });
    expect(new Set(drawings).size).toBe(7);
    for (const html of drawings) {
      expect(html).not.toMatch(/<img|href="http/);
    }
  });

  it("is decorative: hidden from assistive tech", () => {
    const { container } = render(<PlanetArtwork id="baros" />);
    expect(container.querySelector("svg")?.getAttribute("aria-hidden")).toBe("true");
  });
});

describe("GalaxyMap", () => {
  const views = derivePlanets(eceTwin, false);
  const renderMap = () => render(<GalaxyMap views={views} kikoAt="baros" />);

  it("has a viewBox and seven planet nodes on one route", () => {
    const { container } = renderMap();
    expect(container.querySelector("svg.galaxy__svg")?.getAttribute("viewBox")).toBe("0 0 960 330");
    expect(screen.getAllByTestId(/^gnode-/)).toHaveLength(7);
    expect(container.querySelectorAll("path.galaxy__route").length).toBeGreaterThanOrEqual(1);
    expect(container.querySelector("svg title")?.textContent).toMatch(/rota/i);
    expect(container.querySelector("svg desc")).toBeTruthy();
  });

  it("starts with Baros selected as the active route, locked planets say so in text", () => {
    renderMap();
    expect(screen.getByTestId("galaxy-info").dataset.planet).toBe("baros");
    expect(screen.getByTestId("gnode-baros").getAttribute("data-status")).toBe("current");
    const kimara = screen.getByTestId("gnode-kimara");
    expect(kimara.querySelector("title")?.textContent).toMatch(/Kilitli/);
    expect(kimara.textContent).toMatch(/Kilitli/);
  });

  it("selects a planet on click, focus, Enter and Space", () => {
    renderMap();
    const info = () => screen.getByTestId("galaxy-info").dataset.planet;
    fireEvent.click(screen.getByTestId("gnode-mekano"));
    expect(info()).toBe("mekano");
    fireEvent.focus(screen.getByTestId("gnode-enerya"));
    expect(info()).toBe("enerya");
    fireEvent.keyDown(screen.getByTestId("gnode-voltara"), { key: "Enter" });
    expect(info()).toBe("voltara");
    fireEvent.keyDown(screen.getByTestId("gnode-klimya"), { key: " " });
    expect(info()).toBe("klimya");
    expect(screen.getByTestId("gnode-klimya").getAttribute("aria-pressed")).toBe("true");
    expect(screen.getByTestId("gnode-voltara").getAttribute("aria-pressed")).toBe("false");
  });

  it("locked planets open no route; Baros goes to the mission", () => {
    renderMap();
    fireEvent.click(screen.getByTestId("gnode-genya"));
    const info = screen.getByTestId("galaxy-info");
    expect(within(info).queryByRole("link")).toBeNull();
    expect(info.textContent).toMatch(/İmza hareketi/);
    expect(info.textContent).toMatch(/Çift sarmal/);

    fireEvent.click(screen.getByTestId("gnode-baros"));
    const enter = within(screen.getByTestId("galaxy-info")).getByRole("link", { name: "Rotaya gir" });
    expect(enter.getAttribute("href")).toBe("#/ogrenci/gorevlerim");
    expect(within(screen.getByTestId("galaxy-info")).getByRole("link", { name: "Rotayı incele" })).toBeTruthy();
  });

  it("only the map area scrolls sideways", () => {
    const { container } = renderMap();
    const scroll = container.querySelector(".galaxy__scroll");
    expect(scroll?.getAttribute("role")).toBe("region");
    expect(scroll?.getAttribute("tabindex")).toBe("0");
  });
});

describe("DeepSeaPressureScene", () => {
  const show = (stage: Parameters<typeof deriveMission>[0]) => {
    const m = deriveMission(stage, "idle");
    return render(<DeepSeaPressureScene stage={m.stage} scene={m.scene} fill={m.scene.showDensity ? FRESH_AND_SALT : SAME_WATER} />);
  };

  it("is an accessible image with title and description, decoration hidden", () => {
    const { container } = show("misconception_present");
    const svg = container.querySelector("svg")!;
    expect(svg.getAttribute("role")).toBe("img");
    expect(svg.getAttribute("viewBox")).toBe("0 0 700 450");
    expect(container.querySelector("title")?.textContent).toMatch(/geniş tank.*dar tank/);
    expect(container.querySelector("desc")?.textContent).toMatch(/Henüz ölçüm/);
    expect(container.querySelectorAll("[aria-hidden=true]").length).toBeGreaterThan(3);
  });

  it("is fog only before the first answer: no tank, no measure, no tank labels", () => {
    const m = deriveMission("misconception_present", "idle");
    const { container } = render(<DeepSeaPressureScene stage={m.stage} scene={m.scene} fill={SAME_WATER} fogged />);
    const svg = container.querySelector("svg")!;
    expect(container.querySelector("[data-testid=deep-sea-scene]")?.getAttribute("data-fogged")).toBe("true");
    expect(svg.querySelector(".scene__fog")).not.toBeNull();
    expect(svg.querySelector(".scene__sub, .scene__dot")).toBeNull();
    expect(svg.textContent).not.toMatch(/Dar tank|Geniş tank|5 m(?!etre)|birim/);
    expect(svg.textContent).toMatch(/Önce senin tahminin/);
    expect(svg.querySelector("desc")?.textContent).toMatch(/sisle kaplı/);
  });

  it("shows things one step later: ruler, then arrows, then numbers", () => {
    const first = show("misconception_present").container;
    expect(first.textContent).not.toMatch(/5 m(?!etre)/);
    expect(first.querySelector(".scene__arrows")).toBeNull();
    cleanup();
    const depth = show("depth_probe").container;
    expect(depth.textContent).toMatch(/5 m(?!etre)/);
    expect(depth.querySelector(".scene__arrows")).toBeNull();
    expect(depth.textContent).not.toMatch(/birim/);
    expect(depth.querySelector("desc")?.textContent).toMatch(/5 metre/);
    cleanup();
    const density = show("density_transfer").container;
    expect(density.querySelector(".scene__arrows")).not.toBeNull();
    // equal arrows: the drawing does not hint at a winner, only the numbers do
    const lengths = Array.from(density.querySelectorAll(".scene__arrows")).map((g) => {
      const m = /^M(-?[\d.]+) \S+ L(-?[\d.]+)/.exec(g.querySelector("path")?.getAttribute("d") ?? "");
      return m ? Number(m[2]) - Number(m[1]) : NaN;
    });
    expect(lengths).toHaveLength(2);
    expect(lengths[0]).toBe(40);
    expect(lengths[1]).toBe(40);
    expect(density.textContent).not.toMatch(/birim/);
    cleanup();
    const ready = show("ready_to_evaluate").container;
    expect(ready.textContent).toMatch(/birim/);
  });

  it("density step shows one fresh and one salt tank at the same time", () => {
    const { container } = show("density_transfer");
    expect(container.querySelectorAll(".scene__salt").length).toBeGreaterThan(0);
    const text = container.querySelector("svg")!.textContent!;
    // the water names show now; the density figures are numbers and wait for the comparison step
    expect(text).toMatch(/Tatlı su/);
    expect(text).toMatch(/Tuzlu su/);
    expect(text).not.toMatch(/1,00|1,03/);
  });

  it("the density figures appear together with the other numbers, not before", () => {
    const text = show("ready_to_evaluate").container.querySelector("svg")!.textContent!;
    expect(text).toMatch(/Tatlı su \(1,00\)/);
    expect(text).toMatch(/Tuzlu su \(1,03\)/);
  });

  it("never writes the answer, and has no frame or gradient of its own", () => {
    const { container } = show("ready_to_evaluate");
    expect(container.textContent).not.toMatch(/daha riskli|doğru cevap/i);
    expect(container.querySelector("linearGradient, radialGradient")).toBeNull();
    expect(container.querySelector("figure")).toBeNull();
  });

  it("writes depth, density and relative pressure on the drawing", () => {
    const { container } = show("ready_to_evaluate");
    const text = container.querySelector("svg")!.textContent!;
    expect(text).toMatch(/5 m(?!etre)/);
    expect(text).toMatch(/Tuzlu su \(1,03\)/);
    expect(text).toMatch(/5,2 birim/);
    expect(text).toMatch(/5,0 birim/);
  });

  it("is calm after completion", () => {
    const m = deriveMission("ready_to_evaluate", "success");
    const { container } = render(<DeepSeaPressureScene stage={m.stage} scene={m.scene} fill={SAME_WATER} />);
    expect(container.querySelector(".scene--calm")).not.toBeNull();
    expect(container.querySelector("desc")?.textContent).toMatch(/Kanıt gönderildi/);
  });
});

describe("TactileButton", () => {
  it("renders a button or a link and keeps the 44px touch size in css", () => {
    const click = vi.fn();
    render(
      <>
        <TactileButton onClick={click}>Tıkla</TactileButton>
        <TactileButton href="#/x" variant="secondary">
          Git
        </TactileButton>
      </>,
    );
    fireEvent.click(screen.getByRole("button", { name: "Tıkla" }));
    expect(click).toHaveBeenCalledTimes(1);
    expect(screen.getByRole("link", { name: "Git" }).className).toMatch(/tactile--secondary/);
  });

  it("does not fire when disabled", () => {
    const click = vi.fn();
    render(
      <TactileButton onClick={click} disabled>
        Pasif
      </TactileButton>,
    );
    fireEvent.click(screen.getByRole("button", { name: "Pasif" }));
    expect(click).not.toHaveBeenCalled();
  });

  it("supports the three variants", () => {
    render(
      <>
        <TactileButton>Bir</TactileButton>
        <TactileButton variant="secondary">İki</TactileButton>
        <TactileButton variant="success">Üç</TactileButton>
      </>,
    );
    for (const [name, v] of [["Bir", "primary"], ["İki", "secondary"], ["Üç", "success"]]) {
      expect(screen.getByRole("button", { name }).className).toContain(`tactile--${v}`);
    }
  });
});
