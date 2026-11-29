import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { useState } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  AchievementBadge,
  Button,
  ChipGroup,
  Disclosure,
  FactList,
  FileField,
  ProfileSummary,
  ProgressBar,
  RowItem,
  RowList,
  SearchField,
  SectionCard,
  StatusMessage,
  Stepper,
  Tag,
  TagList,
  TextField,
  Toolbar,
} from "./index";

afterEach(cleanup);

describe("Button", () => {
  it("renders a link for hrefs and a button for actions", () => {
    render(
      <>
        <Button href="#/x">Git</Button>
        <Button onClick={() => {}}>Yap</Button>
      </>,
    );
    expect(screen.getByRole("link", { name: "Git" }).getAttribute("href")).toBe("#/x");
    expect(screen.getByRole("button", { name: "Yap" }).getAttribute("type")).toBe("button");
  });

  it("opens external links safely in a new tab and says so", () => {
    render(<Button href="https://example.org">Kaynak</Button>);
    const link = screen.getByRole("link", { name: /Kaynak/ });
    expect(link.getAttribute("target")).toBe("_blank");
    expect(link.getAttribute("rel")).toBe("noopener noreferrer");
    expect(link.textContent).toMatch(/yeni sekmede/);
  });

  it("does not fire onClick when disabled", () => {
    const onClick = vi.fn();
    render(
      <Button onClick={onClick} disabled>
        Pasif
      </Button>,
    );
    fireEvent.click(screen.getByRole("button", { name: "Pasif" }));
    expect(onClick).not.toHaveBeenCalled();
  });
});

describe("ProgressBar", () => {
  it("exposes value to assistive tech and prints it as text", () => {
    render(<ProgressBar label="Puan" value={35} />);
    const bar = screen.getByRole("progressbar", { name: "Puan" });
    expect(bar.getAttribute("aria-valuenow")).toBe("35");
    expect(screen.getByText("35/100")).toBeTruthy();
  });

  it("clamps out-of-range values", () => {
    render(<ProgressBar label="Taşan" value={150} />);
    expect(screen.getByRole("progressbar").getAttribute("aria-valuenow")).toBe("100");
  });
});

describe("Stepper", () => {
  it("marks done, current and todo steps with text, not only color", () => {
    render(
      <Stepper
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
    expect(items[1].getAttribute("aria-current")).toBe("step");
    expect(items[0].textContent).toMatch(/tamamlandı/);
  });

  it("marks everything done when allDone", () => {
    render(<Stepper label="Yol" currentIndex={0} allDone steps={[{ id: "a", label: "Bir" }]} />);
    expect(screen.getByRole("listitem").dataset.state).toBe("done");
  });
});

describe("StatusMessage", () => {
  it("uses role=alert for errors and role=status for the rest", () => {
    render(
      <>
        <StatusMessage kind="error">Hata</StatusMessage>
        <StatusMessage kind="loading">Yükleniyor</StatusMessage>
      </>,
    );
    expect(screen.getByRole("alert").textContent).toMatch(/Hata/);
    expect(screen.getByRole("status").textContent).toMatch(/Yükleniyor/);
  });

  it("offers retry only when a handler is given", () => {
    const retry = vi.fn();
    render(
      <StatusMessage kind="error" onRetry={retry}>
        Hata
      </StatusMessage>,
    );
    fireEvent.click(screen.getByRole("button", { name: "Tekrar dene" }));
    expect(retry).toHaveBeenCalledTimes(1);
  });
});

describe("TextField", () => {
  it("links label, hint and error to the input", () => {
    render(<TextField label="Ad" value="" onChange={() => {}} hint="İpucu" error="Zorunlu" />);
    const input = screen.getByLabelText("Ad");
    expect(input.getAttribute("aria-invalid")).toBe("true");
    const described = input.getAttribute("aria-describedby")!.split(" ");
    expect(described).toHaveLength(2);
    expect(document.getElementById(described[1])?.textContent).toBe("Zorunlu");
  });
});

describe("ChipGroup", () => {
  function Harness() {
    const [sel, setSel] = useState<string[]>([]);
    return (
      <ChipGroup
        legend="Türler"
        options={[
          { value: "a", label: "A" },
          { value: "b", label: "B" },
        ]}
        selected={sel}
        onChange={setSel}
      />
    );
  }

  it("is a labelled group of checkboxes that toggle", () => {
    render(<Harness />);
    const group = screen.getByRole("group", { name: "Türler" });
    const a = within(group).getByRole("checkbox", { name: "A" }) as HTMLInputElement;
    fireEvent.click(a);
    expect(a.checked).toBe(true);
    fireEvent.click(a);
    expect(a.checked).toBe(false);
  });
});

describe("AchievementBadge", () => {
  it.each([
    ["earned", "Kazanıldı"],
    ["locked", "Kilitli"],
    ["preview", "Önizleme · yakında"],
  ] as const)("says %s in text", (state, text) => {
    render(
      <ul>
        <AchievementBadge title="T" description="D" icon="trophy" state={state} />
      </ul>,
    );
    expect(screen.getByText(text)).toBeTruthy();
  });
});

describe("RowList", () => {
  it("renders rows with title, tag and meta, and numbers ordered rows", () => {
    render(
      <>
        <RowList label="Öğrenciler" testId="plain">
          <RowItem title="Ada" tag={<span>Devam ediyor</span>} meta="35/100" testId="r1">
            gövde
          </RowItem>
        </RowList>
        <RowList ordered label="Adımlar" testId="steps">
          <RowItem title="Birinci" />
          <RowItem title="İkinci" />
        </RowList>
      </>,
    );
    expect(screen.getByTestId("plain").tagName).toBe("UL");
    expect(within(screen.getByTestId("r1")).getByText("Ada")).toBeTruthy();
    expect(within(screen.getByTestId("r1")).getByText("35/100")).toBeTruthy();
    expect(within(screen.getByTestId("r1")).getByText("gövde")).toBeTruthy();
    expect(screen.getByTestId("steps").tagName).toBe("OL");
    expect(within(screen.getByTestId("steps")).getAllByRole("listitem")).toHaveLength(2);
  });
});

describe("Disclosure and TagList", () => {
  it("keeps the long text in the page behind a short summary", () => {
    render(<Disclosure summary="Kısa özet">Uzun metnin tamamı</Disclosure>);
    expect(screen.getByText("Kısa özet").tagName).toBe("SUMMARY");
    expect(screen.getByText("Uzun metnin tamamı")).toBeTruthy();
  });

  it("groups tags under a label", () => {
    render(
      <TagList label="Etiketler">
        <Tag>Bir</Tag>
        <Tag>İki</Tag>
      </TagList>,
    );
    expect(within(screen.getByRole("group", { name: "Etiketler" })).getAllByText(/Bir|İki/)).toHaveLength(2);
  });
});

describe("FileField", () => {
  it("is labelled like every field and reports a real pick only", () => {
    const onChange = vi.fn();
    render(<FileField label="Rapor" accept=".xlsx" multiple onChange={onChange} hint="En fazla 60 dosya" />);
    const input = screen.getByLabelText("Rapor");
    expect(input.getAttribute("type")).toBe("file");
    expect(input.getAttribute("aria-describedby")).toBeTruthy();
    // the visible control is the platform button, and it opens the hidden input
    const click = vi.spyOn(input as HTMLInputElement, "click");
    fireEvent.click(screen.getByRole("button", { name: "Dosya seç" }));
    expect(click).toHaveBeenCalledTimes(1);
    fireEvent.change(input, { target: { files: [] } });
    expect(onChange).not.toHaveBeenCalled();
    const file = new File(["x"], "a.xlsx");
    fireEvent.change(input, { target: { files: [file] } });
    expect(onChange).toHaveBeenCalledWith([file]);
  });
});

describe("teacher page building blocks", () => {
  it("FactList renders label and value pairs as a description list", () => {
    render(<FactList facts={[{ label: "Rol", value: "Öğretmen" }, { label: "Sayı", value: 24, testId: "n" }]} />);
    expect(screen.getByText("Rol").tagName).toBe("DT");
    expect(screen.getByTestId("n").textContent).toBe("24");
  });

  it("ProfileSummary shows initials, name, detail and a tag", () => {
    render(<ProfileSummary initials="DÖ" name="Demo Öğretmen" detail="8-A" tag={<Tag>Demo</Tag>} />);
    expect(screen.getByText("DÖ")).toBeTruthy();
    expect(screen.getByText("8-A")).toBeTruthy();
    expect(screen.getByText("Demo")).toBeTruthy();
  });

  it("Toolbar is a labelled search landmark and SearchField keeps a hidden label", () => {
    const onChange = vi.fn();
    render(
      <Toolbar label="Filtreler">
        <SearchField label="Ara" placeholder="Başlık ara" value="" onChange={onChange} />
      </Toolbar>,
    );
    expect(screen.getByRole("search", { name: "Filtreler" })).toBeTruthy();
    const box = screen.getByLabelText("Ara");
    expect(box.getAttribute("type")).toBe("search");
    fireEvent.change(box, { target: { value: "x" } });
    expect(onChange).toHaveBeenCalledWith("x");
  });

  it("SectionCard shows an eyebrow and the danger tone", () => {
    render(
      <SectionCard id="reset" eyebrow="Tehlikeli işlem" title="Sıfırla" tone="danger">
        içerik
      </SectionCard>,
    );
    expect(screen.getByText("Tehlikeli işlem")).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Sıfırla" }).closest("section")?.className).toContain("sc--danger");
  });
});
