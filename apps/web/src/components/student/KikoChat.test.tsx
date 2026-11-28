import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, api } from "../../api/client";
import type { ChatResponse } from "../../api/types";
import { useKikoChat } from "../../features/chat/useKikoChat";
import { KikoChat } from "./KikoChat";

function Harness() {
  const chat = useKikoChat("stu_ece_8a");
  return <KikoChat chat={chat} />;
}

const reply: ChatResponse = {
  session_id: "s",
  kiko_message: "Derinlik arttıkça ne olur?",
  mood: "thinking",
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

const type = (text: string) =>
  fireEvent.change(screen.getByLabelText("Cevabını yaz"), { target: { value: text } });

beforeEach(() => vi.restoreAllMocks());
afterEach(cleanup);

describe("KikoChat", () => {
  it("blocks double submit while a message is in flight", async () => {
    let resolve!: (r: ChatResponse) => void;
    const chat = vi.spyOn(api, "chat").mockImplementation(
      () => new Promise<ChatResponse>((r) => (resolve = r)),
    );
    renderChat();
    type("Kap şekli önemli");
    const form = screen.getByLabelText("Cevabını yaz").closest("form")!;
    fireEvent.submit(form);
    type("Kap şekli gerçekten önemli");
    fireEvent.submit(form);
    await waitFor(() => expect(chat).toHaveBeenCalledTimes(1));
    resolve(reply);
    await screen.findByText(reply.kiko_message);
  });

  it("separates student and Kiko messages and shows the task label", async () => {
    vi.spyOn(api, "chat").mockResolvedValue(reply);
    renderChat();
    expect(screen.getByTestId("task-label").textContent).toBe("Bağımsız görev");
    type("Kap şekli önemli");
    fireEvent.click(screen.getByRole("button", { name: "Gönder" }));
    await screen.findByText(reply.kiko_message);
    const roles = Array.from(document.querySelectorAll("[data-role]")).map(
      (e) => (e as HTMLElement).dataset.role,
    );
    expect(roles).toEqual(["kiko", "student", "kiko"]);
  });

  it("keeps the task alive on timeout and retries the same message", async () => {
    const chat = vi
      .spyOn(api, "chat")
      .mockRejectedValueOnce(new ApiError(408, "timeout", "timeout"))
      .mockResolvedValueOnce(reply);
    renderChat();
    type("Derinlik önemli");
    fireEvent.click(screen.getByRole("button", { name: "Gönder" }));
    await screen.findByText(/Kiko biraz geç kaldı/);
    expect(screen.getByLabelText("Cevabını yaz")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Tekrar dene" }));
    await screen.findByText(reply.kiko_message);
    await waitFor(() => expect(chat).toHaveBeenCalledTimes(2));
    expect(chat.mock.calls[1][0].message).toBe("Derinlik önemli");
    // the student's message is shown once, not duplicated by the retry
    expect(screen.getAllByText("Derinlik önemli")).toHaveLength(1);
  });

  it("shows the fallback badge when the API reports fallback_used", async () => {
    vi.spyOn(api, "chat").mockResolvedValue({ ...reply, fallback_used: true });
    renderChat();
    type("Derinlik");
    fireEvent.click(screen.getByRole("button", { name: "Gönder" }));
    await screen.findByTestId("fallback-badge");
  });
});
