import { afterEach, describe, expect, it, vi } from "vitest";
import { starterHelpEnabled } from "./starters";

afterEach(() => vi.unstubAllEnvs());

describe("starter help flag", () => {
  it("is on by default for the demo", () => {
    vi.stubEnv("VITE_STARTER_HELP", "");
    expect(starterHelpEnabled()).toBe(true);
  });

  it("is on when set to true and off only when set to false", () => {
    vi.stubEnv("VITE_STARTER_HELP", "true");
    expect(starterHelpEnabled()).toBe(true);
    vi.stubEnv("VITE_STARTER_HELP", "false");
    expect(starterHelpEnabled()).toBe(false);
  });
});
