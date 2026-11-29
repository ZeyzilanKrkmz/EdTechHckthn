import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, api } from "../../api/client";
import type { ChatResponse, EvaluateResponse } from "../../api/types";
import { saveChatSession } from "../../features/chat/chatSession";
import { KIKO_OPENING, OPENING_MESSAGE } from "../../features/chat/scenario";
import { useKikoChat } from "../../features/chat/useKikoChat";
import { deriveMission } from "../../features/mission/fsm";
import { HELP_LABEL, HELP_NOTE, HELP_STARTERS, SENTENCE_STARTERS, STARTERS_NOTE } from "../../features/mission/starters";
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

/** A started mission: Kiko's opening is already on the rail, as after the opening request. */
function seedStartedMission() {
  saveChatSession("stu_ece_8a", {
    sessionId: "s",
    messages: [{ id: 0, role: "kiko", text: KIKO_OPENING }],
    state: "misconception_present",
    performance: "independent",
    fallbackUsed: false,
    completed: false,
    scoreChange: null,
  });
}

beforeEach(() => {
  vi.restoreAllMocks();
  window.sessionStorage.clear();
  seedStartedMission();
});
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

  it("opens with the two-tank scenario, not a different one", () => {
    renderChat();
    const first = document.querySelector("[data-role=kiko]")!.textContent!;
    expect(first).toMatch(/iki su tankı/);
    expect(first).toMatch(/5 metre/);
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

describe("starter help (K-026 b)", () => {
  afterEach(() => vi.unstubAllEnvs());

  it("is on by default for the demo, and VITE_STARTER_HELP=false switches it off", () => {
    renderChat();
    expect(screen.getByTestId("starter-help")).toBeTruthy();
    cleanup();
    vi.stubEnv("VITE_STARTER_HELP", "false");
    renderChat();
    expect(screen.queryByTestId("starter-help")).toBeNull();
    expect(screen.getByRole("button", { name: SENTENCE_STARTERS[0] })).toBeTruthy();
  });

  it("is a separate, labelled help that says it makes the task assisted", () => {
    vi.stubEnv("VITE_STARTER_HELP", "true");
    renderChat();
    expect(screen.getByTestId("starter-help-note").textContent).toBe(HELP_NOTE);
    const toggle = screen.getByRole("button", { name: HELP_LABEL });
    expect(toggle.getAttribute("aria-expanded")).toBe("false");
    expect(screen.queryByRole("button", { name: HELP_STARTERS[0] })).toBeNull();
    fireEvent.click(toggle);
    expect(toggle.getAttribute("aria-expanded")).toBe("true");
    for (const h of HELP_STARTERS) expect(h.endsWith("...")).toBe(true);
  });

  it("a message sent with a help starter is assisted, and so is every later message", async () => {
    vi.stubEnv("VITE_STARTER_HELP", "true");
    const chat = vi.spyOn(api, "chat").mockResolvedValue({ ...reply, performance_type: "assisted" });
    renderChat();
    fireEvent.click(screen.getByRole("button", { name: HELP_LABEL }));
    fireEvent.click(screen.getByRole("button", { name: HELP_STARTERS[1] }));
    type(`${HELP_STARTERS[1].replace(/\s*\.\.\.$/, "")} artar çünkü ağırlık artar`);
    fireEvent.click(screen.getByRole("button", { name: "Yanıtı gönder" }));
    await screen.findByText(reply.reply.text);
    expect(chat.mock.calls[0][0].performance_type).toBe("assisted");

    type("Başka bir şey düşündüm");
    fireEvent.click(screen.getByRole("button", { name: "Yanıtı gönder" }));
    await waitFor(() => expect(chat).toHaveBeenCalledTimes(2));
    expect(chat.mock.calls[1][0].performance_type).toBe("assisted");
  });

  it("free starters and own text stay independent", async () => {
    vi.stubEnv("VITE_STARTER_HELP", "true");
    const chat = vi.spyOn(api, "chat").mockResolvedValue(reply);
    renderChat();
    fireEvent.click(screen.getByRole("button", { name: SENTENCE_STARTERS[0] }));
    type("Bence derinlik önemli çünkü yükseklik belirler");
    fireEvent.click(screen.getByRole("button", { name: "Yanıtı gönder" }));
    await screen.findByText(reply.reply.text);
    expect(chat.mock.calls[0][0].performance_type).toBe("independent");
  });

  it("a help starter that was rewritten away is not counted", async () => {
    vi.stubEnv("VITE_STARTER_HELP", "true");
    const chat = vi.spyOn(api, "chat").mockResolvedValue(reply);
    renderChat();
    fireEvent.click(screen.getByRole("button", { name: HELP_LABEL }));
    fireEvent.click(screen.getByRole("button", { name: HELP_STARTERS[0] }));
    type("Kendi cümlemi yazdım, derinlik önemli");
    fireEvent.click(screen.getByRole("button", { name: "Yanıtı gönder" }));
    await screen.findByText(reply.reply.text);
    expect(chat.mock.calls[0][0].performance_type).toBe("independent");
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

describe("mission start and session memory", () => {
  /** Mounts the hook and starts the mission, as the mission page does. */
  function StartHarness() {
    const chat = useKikoChat("stu_ece_8a");
    return (
      <>
        <button type="button" onClick={() => void chat.start()}>
          start
        </button>
        <GuidanceRail chat={chat} kikoMood="curious" />
      </>
    );
  }
  const mount = () =>
    render(
      <QueryClientProvider client={new QueryClient()}>
        <StartHarness />
      </QueryClientProvider>,
    );

  it("asks the backend for Kiko's opening once and shows no student bubble for it", async () => {
    window.sessionStorage.clear();
    const chat = vi.spyOn(api, "chat").mockResolvedValue({ ...reply, reply: { role: "kiko", text: "Benim bir tahminim var." }, state: "misconception_present" });
    mount();
    fireEvent.click(screen.getByText("start"));
    fireEvent.click(screen.getByText("start"));
    await screen.findByText("Benim bir tahminim var.");
    expect(chat).toHaveBeenCalledTimes(1);
    expect(chat.mock.calls[0][0].message).toBe(OPENING_MESSAGE);
    expect(document.querySelectorAll("[data-role=student]")).toHaveLength(0);
  });

  it("falls back to the built-in opening when the request fails: the task is never blocked", async () => {
    window.sessionStorage.clear();
    vi.spyOn(api, "chat").mockRejectedValue(new ApiError(0, "net", "network"));
    mount();
    fireEvent.click(screen.getByText("start"));
    expect(await screen.findByText(/Benim bir tahminim var ama emin değilim/)).toBeTruthy();
  });

  it("restores the conversation after a remount without asking the backend again", () => {
    const chat = vi.spyOn(api, "chat");
    mount();
    fireEvent.click(screen.getByText("start"));
    expect(screen.getByText(/Benim bir tahminim var ama emin değilim/)).toBeTruthy();
    expect(chat).not.toHaveBeenCalled();
  });
});

describe("lost session (demo reset while the tab was open)", () => {
  it("starts the task over instead of a retry that can never work", async () => {
    const opening = { ...reply, session_id: "s2", reply: { role: "kiko" as const, text: "Yeni açılış." }, state: "misconception_present" as const };
    const chat = vi
      .spyOn(api, "chat")
      .mockRejectedValueOnce(new ApiError(404, "Oturum bulunamadı."))
      .mockResolvedValueOnce(opening);
    renderChat();
    type("Bence derinlik önemli.");
    fireEvent.click(screen.getByRole("button", { name: "Yanıtı gönder" }));

    expect(await screen.findByTestId("chat-restarted")).toBeTruthy();
    expect(await screen.findByText("Yeni açılış.")).toBeTruthy();
    expect(screen.queryByText(/Mesajın gönderilemedi/)).toBeNull();
    expect(chat).toHaveBeenCalledTimes(2);
    expect(chat.mock.calls[1][0]).toMatchObject({ session_id: null, message: OPENING_MESSAGE });
    // the old conversation is gone from the screen and from storage
    expect(screen.queryByText("Bence derinlik önemli.")).toBeNull();
    const stored = JSON.parse(window.sessionStorage.getItem("kiko:chat:v1:stu_ece_8a") ?? "{}");
    expect(stored.sessionId).toBe("s2");
  });

  it("keeps the normal retry for other errors", async () => {
    vi.spyOn(api, "chat").mockRejectedValueOnce(new ApiError(500, "boom"));
    renderChat();
    type("Bence derinlik önemli.");
    fireEvent.click(screen.getByRole("button", { name: "Yanıtı gönder" }));
    expect(await screen.findByText(/Mesajın gönderilemedi/)).toBeTruthy();
    expect(screen.queryByTestId("chat-restarted")).toBeNull();
  });
});
