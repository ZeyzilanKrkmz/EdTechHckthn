import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { useDictation } from "./useDictation";

class FakeRecorder {
  state = "inactive";
  ondataavailable: ((e: { data: Blob }) => void) | null = null;
  onstop: (() => void) | null = null;
  start() {
    this.state = "recording";
  }
  stop() {
    this.state = "inactive";
    this.ondataavailable?.({ data: new Blob(["ses"]) });
    this.onstop?.();
  }
}

const stopTrack = vi.fn();
const reply = (body: object, ok = true) =>
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok, status: ok ? 200 : 500, json: async () => body }));

async function record(onText: (t: string) => void) {
  const hook = renderHook(() => useDictation(onText));
  await act(async () => hook.result.current.toggle());
  await act(async () => hook.result.current.toggle());
  await waitFor(() => expect(hook.result.current.state).toBe("idle"));
  return hook.result.current.note;
}

describe("useDictation", () => {
  beforeEach(() => {
    vi.stubGlobal("MediaRecorder", FakeRecorder);
    vi.stubGlobal("navigator", {
      mediaDevices: { getUserMedia: vi.fn().mockResolvedValue({ getTracks: () => [{ stop: stopTrack }] }) },
    });
  });
  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
  });

  it("hands over accepted text and releases the microphone", async () => {
    reply({ accepted: true, text: "Derinlik önemli.", message: null });
    const onText = vi.fn();
    expect(await record(onText)).toMatch(/kontrol et/);
    expect(onText).toHaveBeenCalledWith("Derinlik önemli.");
    expect(stopTrack).toHaveBeenCalled();
  });

  it("never fills the box with a rejected transcript", async () => {
    reply({ accepted: false, text: "", message: "Seni iyi duyamadım." });
    const onText = vi.fn();
    expect(await record(onText)).toBe("Seni iyi duyamadım.");
    expect(onText).not.toHaveBeenCalled();
  });

  it("keeps the student able to type when the service fails", async () => {
    reply({}, false);
    expect(await record(vi.fn())).toMatch(/Yazarak devam/);
  });

  it("explains a denied microphone", async () => {
    vi.stubGlobal("navigator", {
      mediaDevices: { getUserMedia: vi.fn().mockRejectedValue(Object.assign(new Error(), { name: "NotAllowedError" })) },
    });
    const hook = renderHook(() => useDictation(vi.fn()));
    await act(async () => hook.result.current.toggle());
    expect(hook.result.current.note).toMatch(/izni verilmedi/);
    expect(hook.result.current.state).toBe("idle");
  });
});
