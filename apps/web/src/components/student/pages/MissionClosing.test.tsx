import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api } from "../../../api/client";
import type { EvaluateResponse } from "../../../api/types";
import { saveChatSession } from "../../../features/chat/chatSession";
import { useKikoChat } from "../../../features/chat/useKikoChat";
import { deriveMission } from "../../../features/mission/fsm";
import { eceTwin } from "../../../mocks/data";
import { ToastProvider } from "../../../ui";
import { MissionPage } from "./MissionPage";

function Page() {
  const chat = useKikoChat("stu_ece_8a");
  const mission = deriveMission(chat.state, chat.evaluation.isSuccess ? "success" : "idle");
  return <MissionPage chat={chat} mission={mission} kikoMood="curious" />;
}

function seedCompleted(resolved: boolean | null | undefined, evidenceQuote?: string) {
  saveChatSession("stu_ece_8a", {
    sessionId: "s",
    messages: [
      { id: 0, role: "kiko", text: "Merhaba!" },
      { id: 1, role: "student", text: "Basınç derinliğe bağlı." },
    ],
    state: "ready_to_evaluate",
    performance: "independent",
    fallbackUsed: false,
    completed: true,
    scoreChange: { before: 35, after: 70 },
    ...(resolved === undefined ? {} : { resolved }),
    ...(evidenceQuote === undefined ? {} : { evidenceQuote }),
  });
}

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <ToastProvider>
        <Page />
      </ToastProvider>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.restoreAllMocks();
  vi.spyOn(api, "chat").mockRejectedValue(new Error("no network in this test"));
  window.sessionStorage.clear();
});
afterEach(cleanup);

describe("closing card reads the outcome from the evidence, not from the state", () => {
  it("resolved: the success wording, the door, the badge and the discovery card", () => {
    seedCompleted(true);
    renderPage();
    expect(screen.getByRole("heading", { name: "Kiko'yu ikna ettin!" })).toBeTruthy();
    expect(screen.getByTestId("door-opened")).toBeTruthy();
    expect(screen.getByTestId("new-badge")).toBeTruthy();
    expect(screen.getByTestId("found-card")).toBeTruthy();
    expect(screen.queryByTestId("not-resolved")).toBeNull();
  });

  it("quotes the sentence recorded as evidence, not the student's last chat message", () => {
    seedCompleted(true, "Aynı derinlikte basınç aynıdır, tuzlu suda daha fazladır.");
    renderPage();
    const quote = screen.getByTestId("closing-quote").textContent ?? "";
    expect(quote).toMatch(/Aynı derinlikte basınç aynıdır, tuzlu suda daha fazladır/);
    expect(quote).not.toMatch(/Basınç derinliğe bağlı/);
  });

  it("not resolved: neutral wording, the evidence still goes to the teacher, no door/badge/discovery", () => {
    seedCompleted(false);
    renderPage();
    expect(screen.getByRole("heading", { name: "Kanıtın öğretmenine gitti" })).toBeTruthy();
    expect(screen.getByTestId("not-resolved").textContent).toMatch(/henüz tam ikna olmadı/);
    expect(screen.getByTestId("closing-quote").textContent).toMatch(/Kanıt olarak gönderilen cümlen/);
    expect(screen.getByTestId("closing-quote").textContent).toMatch(/öğretmenine gönderildi/);
    expect(screen.queryByTestId("door-opened")).toBeNull();
    expect(screen.queryByTestId("new-badge")).toBeNull();
    expect(screen.queryByTestId("found-card")).toBeNull();
    expect(screen.queryByText(/ikna ettin|altın mühür/)).toBeNull();
    // no answer box on this screen, so the text must not invite another answer
    expect(screen.getByTestId("not-resolved").textContent).not.toMatch(/anlatabilirsin/);
    expect(screen.getByText("Kanıt gönderildi")).toBeTruthy();
    expect(screen.queryByText("Kanıt tamamlandı")).toBeNull();
  });

  it("reads the outcome from the evaluate response", async () => {
    saveChatSession("stu_ece_8a", {
      sessionId: "s",
      messages: [{ id: 0, role: "student", text: "Basınç derinliğe bağlı." }],
      state: "ready_to_evaluate",
      performance: "independent",
      fallbackUsed: false,
      completed: false,
      scoreChange: null,
    });
    // only the fields the hook reads
    vi.spyOn(api, "evaluate").mockResolvedValue({
      evidence: { misconception_resolved: false },
      twin: eceTwin,
    } as EvaluateResponse);
    renderPage();
    fireEvent.click(screen.getByTestId("evaluate-button"));
    expect(await screen.findByRole("heading", { name: "Kanıtın öğretmenine gitti" })).toBeTruthy();
    expect(screen.queryByTestId("door-opened")).toBeNull();
  });

  it("unknown (a session saved before this field): keeps the earlier wording", () => {
    seedCompleted(undefined);
    renderPage();
    expect(screen.getByRole("heading", { name: "Kiko'yu ikna ettin!" })).toBeTruthy();
    expect(screen.queryByTestId("not-resolved")).toBeNull();
  });
});
