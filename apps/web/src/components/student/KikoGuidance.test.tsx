import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, api } from "../../api/client";
import type { ChatResponse, EvaluateResponse } from "../../api/types";
import { useKikoChat } from "../../features/chat/useKikoChat";
import { deriveMission } from "../../features/mission/fsm";
import { SENTENCE_STARTERS, STARTERS_NOTE } from "../../features/mission/starters";
import { eceTwin } from "../../mocks/data";
import { EvidenceComposer } from "./EvidenceComposer";
import { GuidanceRail } from "./GuidanceRail";

/** The rail (Kiko's notes) and the composer (the student's evidence) share one chat state. */
function Harness() {
  const chat = useKikoChat("stu_ece_8a");
  const evaluation = chat.evaluation.isSuccess ? "success" : chat.evaluation.isPending ? "pending" : "idle";
  const mission = deriveMission(chat.state, evaluation);
  return (
    <>
      <GuidanceRail chat={chat} kikoMood="curious" />
      <EvidenceComposer chat={chat} mission={mission} />
    </>
  );
}

const reply: ChatResponse = {
  session_id: "s",
  reply: { role: "kiko", text: "Derinlik arttıkça ne olur?" },
  kiko_mood: "thinking",
  turn_index: 1,
  state: "depth_probe",
  performance_type: "independent",
  fallback_used: false,
};

function renderChat() {
  const qc = new QueryClient({ defaultOptions: { mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <Harness />
    </QueryClientProvider>,
  );
}

const box = () => screen.getByLabelText("Cevabını yaz") as HTMLTextAreaElement;
const type = (text: string) => fireEvent.change(box(), { target: { value: text } });

beforeEach(() => vi.restoreAllMocks());
afterEach(cleanup);

describe("guidance rail and evidence composer", () => {
  it("blocks double submit while a message is in flight", async () => {
    let resolve!: (r: ChatResponse) => void;
    const chat = vi.spyOn(api, "chat").mockImplementation(
      () => new Promise<ChatResponse>((r) => (resolve = r)),
    );
    renderChat();
    type("Kap şekli önemli");
    const form = box().closest("form")!;
    fireEvent.submit(form);
    type("Kap şekli gerçekten önemli");
    fireEvent.submit(form);
    await waitFor(() => expect(chat).toHaveBeenCalledTimes(1));
    resolve(reply);
    await screen.findByText(reply.reply.text);
  });

  it("separates student and Kiko notes", async () => {
    vi.spyOn(api, "chat").mockResolvedValue(reply);
    renderChat();
    type("Kap şekli önemli");
    fireEvent.click(screen.getByRole("button", { name: "Yanıtı gönder" }));
    await screen.findByText(reply.reply.text);
    const roles = Array.from(document.querySelectorAll("[data-role]")).map(
      (e) => (e as HTMLElement).dataset.role,
    );
    expect(roles).toEqual(["kiko", "student", "kiko"]);
  });

  it("gives the latest Kiko question the weight and shows Kiko's face only beside it", async () => {
    vi.spyOn(api, "chat").mockResolvedValue(reply);
    renderChat();
    expect(document.querySelectorAll(".gr__item--active")).toHaveLength(1);
    expect(document.querySelectorAll(".kiko-token")).toHaveLength(1);

    type("Kap şekli önemli");
    fireEvent.click(screen.getByRole("button", { name: "Yanıtı gönder" }));
    await screen.findByText(reply.reply.text);
    const active = document.querySelectorAll(".gr__item--active");
    expect(active).toHaveLength(1);
    expect(active[0].textContent).toContain(reply.reply.text);
    expect(document.querySelectorAll(".kiko-token")).toHaveLength(1);
  });

  it("opens with the A Kuyusu / B Gölü scenario, not a different one", () => {
    renderChat();
    const first = document.querySelector("[data-role=kiko]")!.textContent!;
    expect(first).toMatch(/A Kuyusu/);
    expect(first).toMatch(/B Gölü/);
    expect(first).toMatch(/50 metre/);
    expect(first).toMatch(/10 metre/);
    expect(first).not.toMatch(/baraj/i);
  });

  it("keeps the task alive on timeout and retries the same message", async () => {
    const chat = vi
      .spyOn(api, "chat")
      .mockRejectedValueOnce(new ApiError(408, "timeout", "timeout"))
      .mockResolvedValueOnce(reply);
    renderChat();
    type("Derinlik önemli");
    fireEvent.click(screen.getByRole("button", { name: "Yanıtı gönder" }));
    await screen.findByText(/Kiko biraz geç kaldı/);
    expect(box()).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Tekrar dene" }));
    await screen.findByText(reply.reply.text);
    await waitFor(() => expect(chat).toHaveBeenCalledTimes(2));
    expect(chat.mock.calls[1][0].message).toBe("Derinlik önemli");
    expect(screen.getAllByText("Derinlik önemli")).toHaveLength(1);
  });

  it("shows the fallback badge when the API reports fallback_used", async () => {
    vi.spyOn(api, "chat").mockResolvedValue({ ...reply, fallback_used: true });
    renderChat();
    type("Derinlik");
    fireEvent.click(screen.getByRole("button", { name: "Yanıtı gönder" }));
    await screen.findByTestId("fallback-badge");
  });

  it("the composer is not a card inside a card: it carries no card or panel class", () => {
    renderChat();
    const area = screen.getByTestId("composer-area");
    expect(area.querySelector(".ui-card, .card, .panel")).toBeNull();
  });
});

describe("sentence starters", () => {
  it("only fill the text area: no request, cursor moves there, the student finishes the sentence", () => {
    const chat = vi.spyOn(api, "chat");
    renderChat();
    expect(screen.getByTestId("starters-note").textContent).toBe(STARTERS_NOTE);

    fireEvent.click(screen.getByRole("button", { name: SENTENCE_STARTERS[0] }));
    expect(box().value).toBe(SENTENCE_STARTERS[0]);
    expect(document.activeElement).toBe(box());
    expect(chat).not.toHaveBeenCalled();
    expect(document.querySelectorAll("[data-role=student]")).toHaveLength(0);
  });

  it("never contain a finished answer: every starter is an unfinished sentence", () => {
    for (const s of SENTENCE_STARTERS) expect(s.endsWith("...")).toBe(true);
  });
});

describe("explicit evaluation", () => {
  const ready: ChatResponse = { ...reply, state: "ready_to_evaluate", kiko_mood: "happy" };

  it("does not create evidence by itself: the student asks for it", async () => {
    vi.spyOn(api, "chat").mockResolvedValue(ready);
    const evaluate = vi.spyOn(api, "evaluate").mockResolvedValue({
      evidence: {} as never,
      twin: eceTwin,
      duplicate: false,
      fallback_used: false,
    } as EvaluateResponse);
    renderChat();
    type("Derinlik ve yoğunluk önemli");
    fireEvent.click(screen.getByRole("button", { name: "Yanıtı gönder" }));

    const button = await screen.findByTestId("evaluate-button");
    expect(evaluate).not.toHaveBeenCalled();
    expect(screen.queryByLabelText("Cevabını yaz")).toBeNull();

    fireEvent.click(button);
    await waitFor(() => expect(evaluate).toHaveBeenCalledTimes(1));
  });
});
