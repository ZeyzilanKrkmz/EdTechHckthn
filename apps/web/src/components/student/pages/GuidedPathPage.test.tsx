import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { resetGuideProgress } from "../../../features/universe/guideProgress";
import { eceTwin, mockRecommendations } from "../../../mocks/data";
import type { RecommendationsState } from "../studentTypes";
import { GuidedPathPage } from "./GuidedPathPage";

const state = (over: Partial<RecommendationsState> = {}): RecommendationsState => ({
  recommendations: mockRecommendations,
  isPending: false,
  isError: false,
  isFetching: false,
  refetch: () => {},
  ...over,
});

function renderPath(recs: RecommendationsState = state()) {
  return render(<GuidedPathPage twin={eceTwin} planetId="baros" recs={recs} />);
}

beforeEach(() => {
  window.localStorage.clear();
  act(() => resetGuideProgress());
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("GuidedPathPage", () => {
  it("walks the three steps and then gives the guide key", async () => {
    renderPath();
    await screen.findByTestId("guide-step-look");
    fireEvent.click(screen.getByRole("button", { name: "İncelemeyi bitirdim" }));

    await screen.findByTestId("guide-step-idea");
    const save = screen.getByRole("button", { name: "Fikrimi kaydet" }) as HTMLButtonElement;
    expect(save.disabled).toBe(true);
    fireEvent.change(screen.getByLabelText("Kendi cümlenle yaz"), { target: { value: "kısa" } });
    expect(save.disabled).toBe(true);
    fireEvent.change(screen.getByLabelText("Kendi cümlenle yaz"), {
      target: { value: "Basınç derinliğe bağlı olmalı" },
    });
    expect(save.disabled).toBe(false);
    fireEvent.click(save);

    await screen.findByTestId("guide-step-check");
    fireEvent.click(screen.getByRole("radio", { name: "Geniş kapta daha büyük" }));
    fireEvent.click(screen.getByRole("button", { name: "Cevabı kontrol et" }));
    expect((await screen.findByTestId("guide-hint")).textContent).toMatch(/ipucu/);
    expect(screen.queryByTestId("guide-complete")).toBeNull();

    fireEvent.click(screen.getByRole("radio", { name: "İkisinde de aynı" }));
    expect(screen.queryByTestId("guide-hint")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Cevabı kontrol et" }));

    const done = await screen.findByTestId("guide-complete");
    expect(done.textContent).toMatch(/gümüş mührü/);
    expect(done.textContent).toMatch(/yalnızca kendi başına/);
  });

  it("keeps the progress when the page is opened again", async () => {
    const first = renderPath();
    await screen.findByTestId("guide-step-look");
    fireEvent.click(screen.getByRole("button", { name: "İncelemeyi bitirdim" }));
    await screen.findByTestId("guide-step-idea");
    first.unmount();

    renderPath();
    expect(await screen.findByTestId("guide-step-idea")).toBeTruthy();
  });

  it("explains when no guided content is available and does not block the door", () => {
    const only07 = mockRecommendations.filter((r) => r.content.content_id === "cnt_sivi_07");
    renderPath(state({ recommendations: only07 }));
    expect(screen.getByText(/rehberli bir içerik yok/)).toBeTruthy();
  });

  it("shows an error with retry when recommendations fail", () => {
    const refetch = vi.fn();
    renderPath(state({ isError: true, recommendations: [], refetch }));
    fireEvent.click(screen.getByRole("button", { name: "Tekrar dene" }));
    expect(refetch).toHaveBeenCalledTimes(1);
  });
});
