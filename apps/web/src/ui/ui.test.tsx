import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { useState } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  AchievementBadge,
  Button,
  ChipGroup,
  ProgressBar,
  StatusMessage,
  Stepper,
  TextField,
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
