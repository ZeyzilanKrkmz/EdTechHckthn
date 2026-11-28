import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "../../api/client";
import type { LearningEvidence, TeacherDashboardResponse } from "../../api/types";
import { evidenceState } from "../../features/teacher/evidence";
import { TeacherPortal } from "./TeacherPortal";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const evidence: LearningEvidence = {
  evidence_id: "ev_9021",
  student_id: "stu_ece_8a",
  topic: "sivi_basinci",
  scenario_id: "derin_deniz_baraj_01",
  performance_type: "independent",
  misconception_resolved: true,
  resolved_tag: "sivi_basinci_kap_sekline_baglidir",
  confidence_delta: 35,
  student_quote: "Kap şekli değil, derinlik ve yoğunluk önemlidir.",
  ai_reasoning: "Öğrenci kap genişliği ile derinliği doğru ayırdı.",
  teacher_flag: "ready_for_gaz_basinci",
};

const dashboard = (evidences: LearningEvidence[], independent = 35): TeacherDashboardResponse => ({
  students: [
    {
      student_id: "stu_ece_8a",
      name: "Ece",
      topic: "sivi_basinci",
      assisted_score: 70,
      independent_score: independent,
      status: independent >= 70 ? "mastered" : "needs_simulation",
      active_misconceptions: [],
      evidences,
    },
  ],
});

function renderView(path = "/ogretmen/kanitlar") {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <TeacherPortal path={path} />
    </QueryClientProvider>,
  );
}

describe("evidenceState", () => {
  it("flags assisted, unresolved or explicitly flagged evidence for review", () => {
    expect(evidenceState(evidence)).toBe("suggests_resolved");
    expect(evidenceState({ ...evidence, performance_type: "assisted" })).toBe("needs_review");
    expect(evidenceState({ ...evidence, misconception_resolved: false })).toBe("needs_review");
    expect(evidenceState({ ...evidence, teacher_flag: "needs_review" })).toBe("needs_review");
  });
});

describe("TeacherView", () => {
  it("shows an empty state when there is no evidence", async () => {
    vi.spyOn(api, "getTeacherDashboard").mockResolvedValue(dashboard([]));
    renderView();
    expect(await screen.findByTestId("evidence-empty")).toBeTruthy();
  });

  it("shows assisted and independent scores separately on the overview", async () => {
    vi.spyOn(api, "getTeacherDashboard").mockResolvedValue(dashboard([]));
    renderView("/ogretmen/genel-bakis");
    const independent = await screen.findByTestId("score-independent");
    expect(within(independent).getByText("35")).toBeTruthy();
    expect(within(screen.getByTestId("score-assisted")).getByText("70")).toBeTruthy();
  });

  it("presents quote and AI reasoning together and labels AI as a suggestion", async () => {
    vi.spyOn(api, "getTeacherDashboard").mockResolvedValue(dashboard([evidence], 70));
    renderView();
    const card = await screen.findByTestId("evidence-ev_9021");
    expect(within(card).getByText(/Kap şekli değil, derinlik ve yoğunluk önemlidir/)).toBeTruthy();
    expect(within(card).getByText(evidence.ai_reasoning)).toBeTruthy();
    expect(within(card).getByText("Yapay zekâ çıkarımı (öneri)")).toBeTruthy();
    expect(card.dataset.state).toBe("suggests_resolved");
    expect(screen.getByTestId("ai-notice").textContent).toMatch(/kesin karar değildir/);
  });

  it("marks evidence that needs review", async () => {
    vi.spyOn(api, "getTeacherDashboard").mockResolvedValue(
      dashboard([{ ...evidence, misconception_resolved: false, teacher_flag: "needs_review" }]),
    );
    renderView();
    const card = await screen.findByTestId("evidence-ev_9021");
    expect(card.dataset.state).toBe("needs_review");
    expect(within(card).getByText(/İnceleme gerekli/)).toBeTruthy();
  });

  it("names the sidebar tabs for teachers and badges items waiting for review", async () => {
    vi.spyOn(api, "getTeacherDashboard").mockResolvedValue(
      dashboard([{ ...evidence, misconception_resolved: false }]),
    );
    renderView("/ogretmen/genel-bakis");
    const nav = within(screen.getByRole("navigation", { name: "Öğretmen menüsü" }));
    expect(nav.getByRole("link", { name: /Genel Bakış/ })).toBeTruthy();
    expect(nav.getByRole("link", { name: /Demo Ayarları/ })).toBeTruthy();
    await screen.findByText(/1 öğrenme kanıtı, 1 tanesi/);
    const evidenceLink = await nav.findByRole("link", { name: /Öğrenme Kanıtları\s*1\s*bekliyor/ });
    expect(evidenceLink.getAttribute("href")).toBe("#/ogretmen/kanitlar");
    expect(nav.getByRole("link", { name: /Genel Bakış/ }).getAttribute("aria-current")).toBe("page");
  });

  it("shows an error with retry when the dashboard fails", async () => {
    vi.spyOn(api, "getTeacherDashboard").mockRejectedValue(new Error("boom"));
    renderView();
    expect(await screen.findByRole("button", { name: "Tekrar dene" })).toBeTruthy();
  });
});
