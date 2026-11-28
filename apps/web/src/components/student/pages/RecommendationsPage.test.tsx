import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { eceTwin, mockRecommendations } from "../../../mocks/data";
import type { RecommendationsState } from "../studentTypes";
import { RecommendationsPage } from "./RecommendationsPage";

afterEach(cleanup);

const state = (over: Partial<RecommendationsState> = {}): RecommendationsState => ({
  recommendations: mockRecommendations,
  isPending: false,
  isError: false,
  isFetching: false,
  refetch: () => {},
  ...over,
});

describe("student recommendations", () => {
  it("shows at most 3 short items with student wording and no internals", () => {
    render(<RecommendationsPage twin={eceTwin} recs={state()} />);
    expect(screen.getAllByTestId(/^content-/)).toHaveLength(3);
    expect(screen.queryByTestId("content-cnt_sivi_07")).toBeNull();

    const card = screen.getByTestId("content-cnt_sivi_04");
    expect(within(card).getByText("Neden sana önerdik?")).toBeTruthy();
    expect(card.textContent).toMatch(/Dene ve gör/);
    expect(card.textContent).toMatch(/Takıldığın konuya uygun/);
    // teacher-only information must not leak
    expect(card.textContent).not.toMatch(/cnt_sivi_04/);
    expect(card.textContent).not.toMatch(/90\/100/);
    expect(card.textContent).not.toMatch(/Fenigma/);
  });

  it("shows an empty state when nothing fits the attention span", () => {
    const long = mockRecommendations.filter((r) => r.content.duration_min > 6);
    render(<RecommendationsPage twin={eceTwin} recs={state({ recommendations: long })} />);
    expect(screen.getByText(/sana uygun içerik yok/)).toBeTruthy();
  });

  it("shows a loading state without cards", () => {
    render(<RecommendationsPage twin={eceTwin} recs={state({ isPending: true, recommendations: [] })} />);
    expect(screen.getByRole("status").textContent).toMatch(/hazırlanıyor/);
    expect(screen.queryByTestId(/^content-/)).toBeNull();
  });

  it("shows an error with a tactile retry that calls refetch", () => {
    const refetch = vi.fn();
    render(<RecommendationsPage twin={eceTwin} recs={state({ isError: true, recommendations: [], refetch })} />);
    expect(screen.getByRole("alert").textContent).toMatch(/alınamadı/);
    fireEvent.click(screen.getByRole("button", { name: "Tekrar dene" }));
    expect(refetch).toHaveBeenCalledTimes(1);
  });
});
