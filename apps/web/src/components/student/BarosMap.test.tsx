import { masteryOf } from "../../features/twin/mastery";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { eceTwin } from "../../mocks/data";
import { BarosMap } from "./BarosMap";

afterEach(cleanup);

describe("BarosMap", () => {
  it("re-renders when the twin status changes", () => {
    const { rerender } = render(<BarosMap twin={eceTwin} />);
    expect(screen.getByTestId("zone-derin_deniz_ussu").dataset.status).toBe("needs_simulation");
    expect(screen.getByText("Görev aktif")).toBeTruthy();

    rerender(
      <BarosMap
        twin={{
          ...eceTwin,
          topic_mastery: {
            ...eceTwin.topic_mastery,
            sivi_basinci: { ...masteryOf(eceTwin), status: "mastered" },
          },
        }}
      />,
    );
    expect(screen.getByTestId("zone-derin_deniz_ussu").dataset.status).toBe("mastered");
    expect(screen.getByTestId("zone-zirve_kampi").dataset.status).toBe("available");
  });

  it("shows text and icon, not only color", () => {
    render(<BarosMap twin={eceTwin} />);
    expect(screen.getByText("Tamamlandı")).toBeTruthy();
    expect(screen.getByText("Kilitli, sisli")).toBeTruthy();
  });
});
