import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "../../api/client";
import { eceTwin, mockRecommendations } from "../../mocks/data";
import { RecommendedContent } from "./ContentCards";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <RecommendedContent twin={eceTwin} />
    </QueryClientProvider>,
  );
}

describe("student recommendations", () => {
  it("shows at most 3 short items with student wording and no internals", async () => {
    vi.spyOn(api, "recommend").mockResolvedValue({ recommendations: mockRecommendations });
    renderPage();
    await screen.findByTestId("content-cnt_sivi_04");

    expect(screen.getAllByTestId(/^content-/)).toHaveLength(3);
    expect(screen.queryByTestId("content-cnt_sivi_07")).toBeNull();

    const card = screen.getByTestId("content-cnt_sivi_04");
    expect(card.textContent).toMatch(/Neden sana önerdik/);
    expect(card.textContent).toMatch(/Dene ve gör/);
    expect(card.textContent).toMatch(/Takıldığın konuya uygun/);
    // teacher-only information must not leak
    expect(card.textContent).not.toMatch(/cnt_sivi_04/);
    expect(card.textContent).not.toMatch(/90\/100/);
    expect(card.textContent).not.toMatch(/Fenigma/);
  });

  it("shows an empty state when nothing fits the attention span", async () => {
    vi.spyOn(api, "recommend").mockResolvedValue({
      recommendations: mockRecommendations.filter((r) => r.content.duration_min > 6),
    });
    renderPage();
    expect(await screen.findByText(/sana uygun içerik yok/)).toBeTruthy();
  });

  it("shows an error with retry", async () => {
    vi.spyOn(api, "recommend").mockRejectedValue(new Error("boom"));
    renderPage();
    expect(await screen.findByRole("button", { name: "Tekrar dene" })).toBeTruthy();
  });
});
