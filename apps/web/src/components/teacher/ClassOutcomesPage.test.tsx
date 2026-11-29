import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../../api/client";
import { oyssApi } from "../../api/oyss";
import type { ClassOutcomesResponse, ClassOutcomeStat } from "../../api/types";
import { hasNewAnalysis, setNewAnalysis } from "../../features/teacher/newAnalysis";
import { ClassOutcomesPage } from "./ClassOutcomesPage";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  setNewAnalysis(false);
});

const stat = (outcome: string, patch: Partial<ClassOutcomeStat> = {}): ClassOutcomeStat => ({
  outcome,
  topic: null,
  students_with_data: 20,
  below_threshold: 12,
  average_ratio: 0.35,
  question_count: 1,
  lost_points: 100,
  low_data: false,
  action: "class_review",
  reason: `Gerekçe: ${outcome.slice(0, 10)}`,
  below_threshold_students: [],
  ...patch,
});

const LONG = `Sıvı basıncını etkileyen değişkenleri ${"deneyerek ".repeat(10)}açıklar.`;

const summary = (outcomes: ClassOutcomeStat[]): ClassOutcomesResponse => ({
  class_id: "cls_8a",
  exam_id: "exm_a",
  exam: { academic_year: "2026-2027", course: "Fen Bilimleri", exam_name: "1. Ortak Sınav", grade: 8 },
  threshold: 50,
  roster_size: 24,
  students_with_results: 20,
  coverage_text: "Sınıf: 24 öğrenci · sonucu yüklenen: 20.",
  top_struggles: outcomes.slice(0, 1),
  outcomes,
  disclaimer: "Tek sınav kesin teşhis değildir.",
  generated_at: "2026-11-29T08:00:00Z",
});

function renderPage() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <ClassOutcomesPage />
    </QueryClientProvider>,
  );
}

describe("ClassOutcomesPage", () => {
  it("shows coverage, the top struggle, server order and the full long text", async () => {
    vi.spyOn(oyssApi, "classOutcomes").mockResolvedValue(
      summary([stat(LONG), stat("Gaz basıncı", { action: "none", low_data: true })]),
    );
    renderPage();
    await screen.findByText(/sonucu yüklenen: 20/);
    expect(screen.getByRole("heading", { name: "En çok zorlanılan kazanım" })).toBeTruthy();
    const items = screen.getAllByRole("listitem");
    // the top struggle card, then the server order
    expect(items[0].textContent).toContain("Sınıfla tekrar öner");
    expect(items[1].textContent).toContain("Sınıfla tekrar öner");
    expect(items[2].textContent).toContain("Veri az");
    expect(screen.getAllByText(LONG).length).toBeGreaterThan(0);
  });

  it("asks the server again with the chosen threshold", async () => {
    const get = vi.spyOn(oyssApi, "classOutcomes").mockResolvedValue(summary([stat("Gaz basıncı")]));
    renderPage();
    await screen.findByText(/sonucu yüklenen/);
    expect(get).toHaveBeenLastCalledWith("cls_8a", 50);
    fireEvent.change(screen.getByLabelText("Başarı eşiği"), { target: { value: "40" } });
    await waitFor(() => expect(get).toHaveBeenLastCalledWith("cls_8a", 40));
  });

  it("shows an empty state, not an error, before any result is uploaded", async () => {
    setNewAnalysis(true);
    vi.spyOn(oyssApi, "classOutcomes").mockRejectedValue(new ApiError(404, "Bu sınıf için sınav sonucu yok."));
    renderPage();
    await screen.findByText("Henüz sınav sonucu yok");
    expect(screen.queryByRole("alert")).toBeNull();
    expect(hasNewAnalysis()).toBe(true); // nothing was shown yet
  });

  it("offers retry on a server error", async () => {
    const get = vi
      .spyOn(oyssApi, "classOutcomes")
      .mockRejectedValueOnce(new ApiError(503, "Veritabanına erişilemiyor."))
      .mockResolvedValue(summary([stat("Gaz basıncı")]));
    renderPage();
    expect((await screen.findByRole("alert")).textContent).toContain("Veritabanına erişilemiyor.");
    fireEvent.click(screen.getByRole("button", { name: /Tekrar dene/ }));
    await screen.findByText(/sonucu yüklenen/);
    expect(get).toHaveBeenCalledTimes(2);
  });

  it("marks a new analysis once and clears it when the summary opens", async () => {
    setNewAnalysis(true);
    vi.spyOn(oyssApi, "classOutcomes").mockResolvedValue(summary([stat("Gaz basıncı")]));
    renderPage();
    await screen.findByText("Yeni analiz");
    await waitFor(() => expect(hasNewAnalysis()).toBe(false));
  });
});
