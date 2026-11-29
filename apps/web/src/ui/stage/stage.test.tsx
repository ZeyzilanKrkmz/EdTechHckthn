import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import {
  AnnotationRail,
  AtlasEmpty,
  Catalog,
  CollectionShelf,
  EditorialFrame,
  EvidenceRail,
  LearningCanvas,
  ProgressSpine,
  SpecimenSlot,
} from "../index";

afterEach(cleanup);

describe("EvidenceRail", () => {
  const values = [
    { kind: "independent", label: "Tek başına", value: 35, testId: "v-ind" },
    { kind: "assisted", label: "Destekle", value: 70, testId: "v-ass" },
    { kind: "energy", label: "Enerji", value: 62, testId: "v-en" },
  ] as const;

  it("puts all values on one 0..100 line, each with its own marker shape", () => {
    const { container } = render(<EvidenceRail title="Puanlar" values={values} />);
    expect(container.querySelectorAll(".er__line")).toHaveLength(1);
    const markers = Array.from(container.querySelectorAll<HTMLElement>(".er__marker"));
    expect(markers.map((m) => m.style.left)).toEqual(["35%", "70%", "62%"]);
    expect(markers.map((m) => m.className.split(" ").pop())).toEqual([
      "er__marker--independent",
      "er__marker--assisted",
      "er__marker--energy",
    ]);
  });

  it("writes every value as text, so color is never the only signal", () => {
    render(<EvidenceRail title="Puanlar" values={values} />);
    expect(within(screen.getByTestId("v-ind")).getByText("35/100")).toBeTruthy();
    expect(within(screen.getByTestId("v-ass")).getByText("70/100")).toBeTruthy();
    expect(within(screen.getByTestId("v-en")).getByText("62/100")).toBeTruthy();
  });

  it("clamps out-of-range values onto the line", () => {
    const { container } = render(
      <EvidenceRail title="x" values={[{ kind: "energy", label: "e", value: 140 }]} />,
    );
    expect(container.querySelector<HTMLElement>(".er__marker")?.style.left).toBe("100%");
  });
});

describe("SpecimenSlot and CollectionShelf", () => {
  it("shows earned, active and locked in different ways, each in words", () => {
    render(
      <CollectionShelf id="s" title="Raf">
        <SpecimenSlot number={1} name="Bir" state="earned" icon="shield" condition="Kanıtladın" testId="a" />
        <SpecimenSlot number={2} name="İki" state="active" icon="trophy" condition="Görevi çöz" testId="b">
          <button type="button">Devam</button>
        </SpecimenSlot>
        <SpecimenSlot number={3} name="Üç" state="locked" icon="planet" condition="Önce İki'yi kazan" testId="c" />
      </CollectionShelf>,
    );
    const earned = screen.getByTestId("a");
    expect(earned.querySelector(".slot__plinth")).not.toBeNull();
    expect(earned.querySelector(".slot__seal")).not.toBeNull();
    expect(earned.textContent).toContain("Kanıtladın");

    const active = screen.getByTestId("b");
    expect(active.textContent).toContain("Açık yuva: Görevi çöz");
    expect(within(active).getByRole("button", { name: "Devam" })).toBeTruthy();

    const locked = screen.getByTestId("c");
    expect(locked.textContent).toContain("Kilitli: Önce İki'yi kazan");
    expect(locked.querySelector(".slot__seal")).toBeNull();
    expect(locked.querySelector(".slot__plinth")).toBeNull();
  });

  it("numbers the slots and keeps them in a list on a shelf board", () => {
    const { container } = render(
      <CollectionShelf id="s" title="Raf" note="Not">
        <SpecimenSlot number={7} name="X" state="locked" icon="lock" condition="y" />
      </CollectionShelf>,
    );
    expect(container.querySelector(".slot__no")?.textContent).toBe("07");
    expect(container.querySelector(".shelf__board")).not.toBeNull();
    expect(screen.getByRole("list")).toBeTruthy();
  });

  it("Catalog is a plain numbered list", () => {
    render(<Catalog items={[{ number: 4, name: "Soru Avcısı", rule: "5 soru sor", testId: "row" }]} />);
    const row = screen.getByTestId("row");
    expect(row.textContent).toContain("04");
    expect(row.textContent).toContain("Soru Avcısı");
    expect(row.textContent).toContain("5 soru sor");
  });

  it("AtlasEmpty explains the next discovery without blank card silhouettes", () => {
    const { container } = render(<AtlasEmpty>İlk kartın burada açılacak.</AtlasEmpty>);
    expect(container.querySelectorAll(".atlas-empty__ghost")).toHaveLength(0);
    expect(container.querySelector(".atlas-empty__page .icon")).not.toBeNull();
    expect(screen.queryByRole("alert")).toBeNull();
    expect(screen.queryByRole("status")).toBeNull();
    expect(screen.getByText("İlk kartın burada açılacak.")).toBeTruthy();
  });
});

describe("frames, rails and spine", () => {
  it("EditorialFrame is a labelled region with a quiet label", () => {
    render(
      <EditorialFrame label="Aktif görev" labelledBy="t">
        <h2 id="t">Başlık</h2>
      </EditorialFrame>,
    );
    expect(screen.getByRole("region", { name: "Başlık" })).toBeTruthy();
    expect(screen.getByText("Aktif görev").className).toBe("ef__label");
  });

  it("AnnotationRail is a complementary landmark named by its title", () => {
    render(
      <AnnotationRail title="Kiko'nun notu" id="n">
        <p>Not</p>
      </AnnotationRail>,
    );
    expect(screen.getByRole("complementary", { name: "Kiko'nun notu" })).toBeTruthy();
  });

  it("ProgressSpine is one ordered list with a single current step", () => {
    render(
      <ProgressSpine
        label="Yol"
        currentIndex={1}
        steps={[
          { id: "a", label: "Bir" },
          { id: "b", label: "İki" },
          { id: "c", label: "Üç" },
        ]}
      />,
    );
    const items = within(screen.getByRole("list", { name: "Yol" })).getAllByRole("listitem");
    expect(items.map((i) => i.dataset.state)).toEqual(["done", "current", "todo"]);
    expect(items.filter((i) => i.getAttribute("aria-current") === "step")).toHaveLength(1);
  });

  it("LearningCanvas only arranges its children: no surface of its own", () => {
    const { container } = render(
      <LearningCanvas>
        <p>x</p>
      </LearningCanvas>,
    );
    expect(container.querySelector(".lc")?.className).toBe("lc");
    expect(container.querySelector(".ui-card")).toBeNull();
  });
});
