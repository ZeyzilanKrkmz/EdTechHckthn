import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "../../api/client";
import { eceTwin, mockRecommendations } from "../../mocks/data";
import { ContentReviewPage } from "./ContentReviewPage";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("teacher content review", () => {
  it("shows full metadata and explains who sees what", async () => {
    vi.spyOn(api, "recommend").mockResolvedValue({
      student_id: "stu_ece_8a",
      topic: "sivi_basinci",
      recommendations: mockRecommendations,
    });
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <ContentReviewPage twin={eceTwin} />
      </QueryClientProvider>,
    );
    const shown = await screen.findByTestId("review-cnt_sivi_04");
    expect(shown.dataset.visible).toBe("true");
    expect(within(shown).getByText("cnt_sivi_04")).toBeTruthy();
    expect(within(shown).getByText("90/100")).toBeTruthy();
    expect(within(shown).getByText("Öğrenciye gösterilir")).toBeTruthy();

    const hidden = screen.getByTestId("review-cnt_sivi_07");
    expect(hidden.dataset.visible).toBe("false");
    expect(within(hidden).getByText("Öğrenciden gizlenir")).toBeTruthy();
    expect(hidden.textContent).toMatch(/dikkat süresini aşıyor/);
    expect(hidden.textContent).toMatch(/https değil/);
  });
});
