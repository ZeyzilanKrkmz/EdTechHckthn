import { describe, expect, it } from "vitest";
import { INITIAL_PRESENCE, presenceReducer, speakingMs, type PresenceEvent, type PresenceState } from "./presence";

const run = (events: PresenceEvent[], from: PresenceState = INITIAL_PRESENCE) =>
  events.reduce(presenceReducer, from);

describe("Kiko presence reducer", () => {
  it("is deterministic: the same events always give the same result", () => {
    const events: PresenceEvent[] = [{ type: "focus" }, { type: "input", chars: 4 }, { type: "send" }];
    expect(run(events)).toEqual(run(events));
  });

  it("turns toward the student when the box is focused, hears typing, listens during a pause", () => {
    expect(run([{ type: "focus" }]).mode).toBe("listening");
    expect(run([{ type: "focus" }, { type: "input", chars: 3 }]).mode).toBe("hearing");
    expect(run([{ type: "focus" }, { type: "input", chars: 3 }, { type: "pause" }]).mode).toBe("listening");
    expect(run([{ type: "focus" }, { type: "input", chars: 3 }, { type: "blur" }]).mode).toBe("idle");
  });

  it("never interrupts himself: typing while thinking or speaking does not change the mode", () => {
    const thinking = run([{ type: "focus" }, { type: "input", chars: 3 }, { type: "send" }]);
    expect(thinking.mode).toBe("thinking");
    expect(presenceReducer(thinking, { type: "input", chars: 2 }).mode).toBe("thinking");
    const speaking = presenceReducer(thinking, { type: "reply", progressed: false });
    expect(presenceReducer(speaking, { type: "blur" }).mode).toBe("speaking");
  });

  it("a reply that moved the simulation forward ends with a pleased beat, then rests", () => {
    const afterReply = run([{ type: "focus" }, { type: "send" }, { type: "reply", progressed: true }]);
    expect(afterReply.mode).toBe("speaking");
    const pleased = presenceReducer(afterReply, { type: "settle" });
    expect(pleased.mode).toBe("encouraging");
    expect(presenceReducer(pleased, { type: "settle" }).mode).toBe("listening");
  });

  it("remembers a pause that happened while he was busy: he does not go back to hearing a silent box", () => {
    const state = run([
      { type: "focus" },
      { type: "input", chars: 5 },
      { type: "send" },
      { type: "reply", progressed: false },
      { type: "input", chars: 3 },
      { type: "pause" },
      { type: "settle" },
    ]);
    expect(state.mode).toBe("listening");
  });

  it("a reply that did not move forward goes straight back to listening, no cheering", () => {
    const state = run([{ type: "focus" }, { type: "send" }, { type: "reply", progressed: false }, { type: "settle" }]);
    expect(state.mode).toBe("listening");
  });

  it("stays warm on failure and celebrates completion, then settles", () => {
    expect(run([{ type: "send" }, { type: "fail" }]).mode).toBe("reassuring");
    expect(run([{ type: "send" }, { type: "fail" }, { type: "settle" }]).mode).toBe("idle");
    expect(run([{ type: "complete" }]).mode).toBe("cheering");
    expect(run([{ type: "complete" }, { type: "settle" }]).mode).toBe("idle");
  });

  it("never reads the content of what the student wrote: events carry only a character count", () => {
    const state = presenceReducer(INITIAL_PRESENCE, { type: "input", chars: 120 });
    expect(Object.keys(state).sort()).toEqual(["chars", "focused", "mode", "paused", "pleased"]);
  });

  it("speaking time is bounded: short replies are quick, long ones never exceed 2.6 s", () => {
    expect(speakingMs("Evet")).toBe(700);
    expect(speakingMs("x".repeat(500))).toBe(2600);
  });
});
