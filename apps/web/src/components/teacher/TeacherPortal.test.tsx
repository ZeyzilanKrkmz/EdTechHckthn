import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "../../api/client";
import type { LearningEvidence, TeacherDashboardResponse } from "../../api/types";
import { evidenceState } from "../../features/teacher/evidence";
import { ToastProvider } from "../../ui";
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
  generated_at: "2026-11-28T10:15:00Z",
  students: [
    {
      student_id: "stu_ece_8a",
      name: "Ece",
      grade: 8,
      topic_mastery: {
        sivi_basinci: {
          assisted_score: 70,
          independent_score: independent,
          status: independent >= 70 ? "mastered" : "needs_simulation",
          active_misconceptions: [],
        },
      },
      evidences,
    },
  ],
});

function renderView(path = "/ogretmen/kanitlar") {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <ToastProvider>
        <TeacherPortal path={path} />
      </ToastProvider>
    </QueryClientProvider>,
  );
}

describe("evidenceState", () => {
  it("flags assisted, unresolved or explicitly flagged evidence for review", () => {
    expect(evidenceState(evidence)).toBe("suggests_resolved");
    expect(evidenceState({ ...evidence, performance_type: "assisted" })).toBe("needs_review");
    expect(evidenceState({ ...evidence, misconception_resolved: false })).toBe("needs_review");
    expect(evidenceState({ ...evidence, teacher_flag: "needs_teacher_review" })).toBe("needs_review");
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
    // the overview reads the whole class, not just the demo student
    vi.spyOn(api, "getClassDashboard").mockResolvedValue(dashboard([]));
    renderView("/ogretmen/genel-bakis");
    const independent = await screen.findByTestId("score-independent");
    expect(independent.textContent).toContain("35/100");
    expect(screen.getByTestId("score-assisted").textContent).toContain("70/100");
  });

  it("shows the next step in its own box, split from the AI reasoning", async () => {
    const withNext = {
      ...evidence,
      ai_reasoning: "Öğrenci derinliği doğru ayırdı. Sonraki adım: ipucusuz yeni bir örnek sorun.",
    };
    vi.spyOn(api, "getTeacherDashboard").mockResolvedValue(dashboard([withNext], 70));
    renderView();
    const card = await screen.findByTestId("evidence-ev_9021");
    expect(within(card).getByTestId("evidence-next").textContent).toContain("ipucusuz yeni bir örnek sorun.");
    expect(within(card).getByText("Öğrenci derinliği doğru ayırdı.")).toBeTruthy();
    expect(card.textContent?.match(/Sonraki adım/g)).toHaveLength(1);
  });

  it("shows no next-step box when the reasoning has none", async () => {
    vi.spyOn(api, "getTeacherDashboard").mockResolvedValue(dashboard([evidence], 70));
    renderView();
    const card = await screen.findByTestId("evidence-ev_9021");
    expect(within(card).queryByTestId("evidence-next")).toBeNull();
  });

  it("presents quote and AI reasoning together and labels AI as a suggestion", async () => {
    vi.spyOn(api, "getTeacherDashboard").mockResolvedValue(dashboard([evidence], 70));
    renderView();
    const card = await screen.findByTestId("evidence-ev_9021");
    expect(within(card).getByText(/Kap şekli değil, derinlik ve yoğunluk önemlidir/)).toBeTruthy();
    expect(within(card).getByText(evidence.ai_reasoning)).toBeTruthy();
    expect(within(card).getByText("AI'ın önerisi")).toBeTruthy();
    expect(within(card).getByText(/Bağımsız skor \+35 güncellendi/)).toBeTruthy();
    expect(within(card).getByText("İncelemenizi bekliyor")).toBeTruthy();
    expect(card.dataset.state).toBe("suggests_resolved");
    expect(screen.getByTestId("ai-notice").textContent).toMatch(/kesin karar değildir/);
  });

  it("marks evidence that needs review", async () => {
    vi.spyOn(api, "getTeacherDashboard").mockResolvedValue(
      dashboard([{ ...evidence, misconception_resolved: false, teacher_flag: "needs_teacher_review" }]),
    );
    renderView();
    const card = await screen.findByTestId("evidence-ev_9021");
    expect(card.dataset.state).toBe("needs_review");
    expect(within(card).getByText("İncelemenizi bekliyor")).toBeTruthy();
    expect(within(card).getByText(/Kanıtı onaylama ve ek kanıt isteme yakında/)).toBeTruthy();
  });

  it("names the sidebar tabs for teachers and badges items waiting for review", async () => {
    vi.spyOn(api, "getTeacherDashboard").mockResolvedValue(
      dashboard([{ ...evidence, misconception_resolved: false }]),
    );
    renderView("/ogretmen/genel-bakis");
    const nav = within(screen.getByRole("navigation", { name: "Öğretmen menüsü" }));
    expect(nav.getByRole("link", { name: /Genel Bakış/ })).toBeTruthy();
    expect(nav.getByRole("link", { name: /Demo Ayarları/ })).toBeTruthy();
    const evidenceLink = await nav.findByRole("link", { name: /Öğrenme Kanıtları\s*1\s*bekliyor/ });
    expect(evidenceLink.getAttribute("href")).toBe("#/ogretmen/kanitlar");
    expect(nav.getByRole("link", { name: /Genel Bakış/ }).getAttribute("aria-current")).toBe("page");
  });

  it("shows an error with retry when the dashboard fails", async () => {
    vi.spyOn(api, "getTeacherDashboard").mockRejectedValue(new Error("boom"));
    renderView();
    expect(await screen.findByRole("button", { name: "Tekrar dene" })).toBeTruthy();
  });

  it("requires confirmation before resetting demo data", async () => {
    const reset = vi.spyOn(api, "resetDemo").mockResolvedValue({
      status: "reset",
      student_id: "stu_ece_8a",
      independent_score: 35,
      evidence_count: 0,
    });
    renderView("/ogretmen/demo");
    fireEvent.click(screen.getByRole("button", { name: "Demoyu sıfırlamayı başlat" }));
    expect(screen.getByRole("alertdialog")).toBeTruthy();
    expect(reset).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Demoyu şimdi sıfırla" }));
    await waitFor(() => expect(reset).toHaveBeenCalledTimes(1));
    expect(await screen.findByText("Demo başlangıç durumuna döndü.")).toBeTruthy();
  });
});
