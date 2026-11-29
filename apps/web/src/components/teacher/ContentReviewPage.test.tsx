import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "../../api/client";
import type { RecommendRequest, TeacherDashboardResponse } from "../../api/types";
import { eceTwin, mockRecommendations } from "../../mocks/data";
import { ContentReviewPage } from "./ContentReviewPage";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const byId = (id: string) => mockRecommendations.find((r) => r.content.content_id === id)!;

function renderClass() {
  const dashboard: TeacherDashboardResponse = {
    generated_at: "2026-11-29T10:00:00Z",
    ai_disclaimer: "x",
    students: [
      { student_id: "stu_ece_8a", name: "Ece", grade: 8, topic_mastery: eceTwin.topic_mastery, evidences: [] },
      { student_id: "stu_ornek_01", name: "Arda", grade: 8, topic_mastery: eceTwin.topic_mastery, evidences: [] },
    ],
  };
  vi.spyOn(api, "getClassDashboard").mockResolvedValue(dashboard);
  vi.spyOn(api, "recommend").mockImplementation(async (body: RecommendRequest) => ({
    student_id: body.student_id,
    topic: "sivi_basinci",
    // Ece: the full mock list (cnt_sivi_07 is http, so students never see it); Arda: two items.
    recommendations: body.student_id === "stu_ece_8a" ? mockRecommendations : [byId("cnt_sivi_04"), byId("cnt_sivi_02")],
  }));
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={qc}>
      <ContentReviewPage />
    </QueryClientProvider>,
  );
}

describe("teacher content review", () => {
  it("lists only what students are shown, for the whole class", async () => {
    renderClass();
    expect(screen.getByText(/en uygun içerikleri seçip sunuyoruz/)).toBeTruthy();
    const shared = await screen.findByTestId("review-cnt_sivi_04");
    expect(within(shared).getByText("2 öğrenciye gösteriliyor")).toBeTruthy();
    expect(within(shared).getByText("Ece, Arda")).toBeTruthy();
    expect(within(screen.getByTestId("review-cnt_sivi_09")).getByText("1 öğrenciye gösteriliyor")).toBeTruthy();
    // Hidden by the student-screen rule: never listed, no "hidden" wording anywhere.
    expect(screen.queryByTestId("review-cnt_sivi_07")).toBeNull();
    expect(screen.queryByText(/gizle/i)).toBeNull();
  });

  it("filters to one student's own list", async () => {
    renderClass();
    await screen.findByTestId("review-cnt_sivi_04");
    fireEvent.change(screen.getByLabelText("Öğrenci"), { target: { value: "stu_ornek_01" } });
    expect(screen.queryByTestId("review-cnt_sivi_09")).toBeNull();
    const own = screen.getByTestId("review-cnt_sivi_02");
    expect(within(own).getByText("Bu öğrenciye gösteriliyor")).toBeTruthy();
    expect(screen.getByText("2 içerik")).toBeTruthy();
  });
});
