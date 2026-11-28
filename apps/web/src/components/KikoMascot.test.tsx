import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import type { KikoMood } from "../api/types";
import { MOOD_LABEL } from "../features/kiko/moods";
import { KikoMascot } from "./KikoMascot";

afterEach(cleanup);

const moods: KikoMood[] = ["curious", "thinking", "happy", "concerned"];

describe("KikoMascot", () => {
  it.each(moods)("renders %s with a text label and accessible name", (mood) => {
    render(<KikoMascot mood={mood} />);
    expect(screen.getByTestId("kiko-mascot").dataset.mood).toBe(mood);
    expect(screen.getByText(MOOD_LABEL[mood])).toBeTruthy();
    expect(screen.getByRole("img").getAttribute("aria-label")).toContain("Kiko");
  });

  it("has a distinct label for every mood", () => {
    expect(new Set(Object.values(MOOD_LABEL)).size).toBe(4);
  });
});
