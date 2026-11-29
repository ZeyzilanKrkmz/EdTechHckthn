import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../../api/client";
import { oyssApi } from "../../api/oyss";
import type { ClassOutcomesResponse, StudentOutcomesResponse } from "../../api/types";
import { StudentAnalysis } from "./StudentAnalysis";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const students = [
  { student_id: "stu_ece_8a", name: "Ece" },
  { student_id: "stu_b", name: "Banu" },
];

const outcome = (text: string, points: number, max: number) => ({
  outcome: text,
  topic: text.startsWith("Sıvı") ? ("sivi_basinci" as const) : null,
  points,
  max_points: max,
  ratio: points / max,
  question_count: 1,
});

const classSummary = {
  outcomes: [{ outcome: "Sıvı kazanımı", average_ratio: 0.35 }],
} as unknown as ClassOutcomesResponse;

const result: StudentOutcomesResponse = {
  student_id: "stu_ece_8a",
  disclaimer: "Tek sınav kesin teşhis değildir.",
  exams: [
    {
      exam_id: "exm_a",
      exam: { academic_year: "2026-2027", course: "Fen Bilimleri", exam_name: "1. Ortak Sınav", grade: 8 },
      total_points: 19,
      max_total: 30,
      outcomes: [outcome("İklim kazanımı", 15, 15), outcome("Sıvı kazanımı", 4, 15)],
    },
  ],
};

function renderIt() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <StudentAnalysis students={students} />
    </QueryClientProvider>,
  );
}

describe("StudentAnalysis", () => {
  it("shows total, weakest first, levels in words and the class average", async () => {
    vi.spyOn(oyssApi, "classOutcomes").mockResolvedValue(classSummary);
    vi.spyOn(oyssApi, "studentOutcomes").mockResolvedValue(result);
    renderIt();
    await screen.findByText("19 / 30");
    const items = screen.getAllByRole("listitem");
    expect(items[0].textContent).toContain("Desteklenmeli");
    expect(items[0].textContent).toContain("4 / 15 puan · %27 · 1 soru · sınıf ortalaması %35");
    expect(items[1].textContent).toContain("İyi");
    expect(screen.getByText("Tek sınav kesin teşhis değildir.")).toBeTruthy();
  });

  it("loads the picked student and explains when they have no result", async () => {
    vi.spyOn(oyssApi, "classOutcomes").mockResolvedValue(classSummary);
    const get = vi
      .spyOn(oyssApi, "studentOutcomes")
      .mockImplementation(async (id) => (id === "stu_b" ? { student_id: id, exams: [] } : result));
    renderIt();
    await screen.findByText("19 / 30");
    fireEvent.change(screen.getByLabelText("Öğrenci"), { target: { value: "stu_b" } });
    await screen.findByText(/kaydedilmiş sınav sonucu yok/);
    expect(get).toHaveBeenLastCalledWith("stu_b");
  });

  it("stays hidden until the class has saved results", async () => {
    const summary = vi.spyOn(oyssApi, "classOutcomes").mockRejectedValue(new ApiError(404, "yok"));
    const get = vi.spyOn(oyssApi, "studentOutcomes");
    renderIt();
    await waitFor(() => expect(summary).toHaveBeenCalled());
    expect(screen.queryByText("Öğrenci analizi")).toBeNull();
    expect(get).not.toHaveBeenCalled();
  });
});
