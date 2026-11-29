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
  it("counts students per topic, suggests actions and lists each outcome once", async () => {
    vi.spyOn(oyssApi, "classOutcomes").mockResolvedValue(
      summary([
        stat(LONG, { topic: "sivi_basinci" }),
        stat("Gaz basıncı örneği", { topic: "gaz_basinci", below_threshold: 2, action: "targeted_practice" }),
        stat("İklim kazanımı", { below_threshold: 0, action: "none" }),
      ]),
    );
    renderPage();
    await screen.findByRole("heading", { name: "Üzerinde durulması gereken konular" });

    const text = document.body.textContent ?? "";
    expect(text).toContain("20 öğrencinin 12 tanesi %50 sınırının altında");
    expect(text).toContain("Deney: farklı yüksekliklerinden delinmiş");
    expect(text).toContain("Eşik altındaki 2 öğrenciye ek çalışma verin.");
    expect(text).toContain("karar öğretmenindir");
    expect(screen.getAllByText("En çok zorlanılan")).toHaveLength(1);
    // Shown once: the full text in the details, no second "all outcomes" copy.
    expect(screen.getAllByText(LONG)).toHaveLength(1);
    expect(screen.getAllByText("İklim kazanımı")).toHaveLength(1);
  });

  it("puts short ideas in Kiko's box with safe links", async () => {
    vi.spyOn(oyssApi, "classOutcomes").mockResolvedValue(
      summary([stat("Sıvı kazanımı", { topic: "sivi_basinci" })]),
    );
    renderPage();
    const box = await screen.findByRole("complementary", { name: "Kiko'nun önerisi" });
    expect(box.textContent).not.toContain("Yeniden anlatın");
    expect(box.textContent).toContain("Cevap: Eşittir.");
    const links = Array.from(box.querySelectorAll("a"));
    expect(links.map((a) => a.textContent)).toEqual(
      expect.arrayContaining([expect.stringContaining("PhET"), expect.stringContaining("Kahoot"), expect.stringContaining("Wooclap")]),
    );
    for (const a of links) {
      expect(a.getAttribute("href")).toMatch(/^https:\/\//);
      expect(a.getAttribute("rel")).toBe("noopener noreferrer");
    }
  });

  it("says the class picture is not there yet when only a few results are saved", async () => {
    vi.spyOn(oyssApi, "classOutcomes").mockResolvedValue({
      ...summary([stat("Gaz basıncı örneği", { average_ratio: 0.6 })]),
      students_with_results: 1,
    });
    renderPage();
    await screen.findByText(/Yalnız 1 öğrencinin sonucu kayıtlı/);
    expect(document.body.textContent).toContain("Sınıf ortalaması %60");
    expect(screen.getByText("Geliştirilebilir")).toBeTruthy();
  });

  it("gives no suggestions when nobody is below the threshold", async () => {
    vi.spyOn(oyssApi, "classOutcomes").mockResolvedValue(
      summary([stat("İklim kazanımı", { below_threshold: 0, action: "none" })]),
    );
    renderPage();
    await screen.findByText("Bu eşikte eşik altında kalan öğrenci yok.");
    expect(screen.queryByRole("complementary", { name: "Kiko'nun önerisi" })).toBeNull();
  });

  it("asks the server again with the chosen threshold", async () => {
    const get = vi.spyOn(oyssApi, "classOutcomes").mockResolvedValue(summary([stat("Gaz basıncı")]));
    renderPage();
    await screen.findByRole("heading", { name: "Üzerinde durulması gereken konular" });
    expect(get).toHaveBeenLastCalledWith("cls_8a", 50);
    fireEvent.change(screen.getByLabelText("Başarı sınırı"), { target: { value: "40" } });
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
    await screen.findByRole("heading", { name: "Üzerinde durulması gereken konular" });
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
