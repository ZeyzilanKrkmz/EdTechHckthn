import { act, cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { resetGuideProgress } from "../../../features/universe/guideProgress";
import { eceTwin } from "../../../mocks/data";
import { StudentProfilePage } from "./StudentProfilePage";
import { UniversePage } from "./UniversePage";
import { TeacherProfilePage } from "../../teacher/TeacherProfilePage";

beforeEach(() => {
  window.localStorage.clear();
  act(() => resetGuideProgress());
});
afterEach(cleanup);

describe("Evren game layer", () => {
  it("shows the explorer HUD with level, next goal and four counters", () => {
    render(<UniversePage twin={eceTwin} />);
    const hud = screen.getByTestId("explorer-hud");
    expect(within(hud).getByText(/Seviye 2 · Derin Deniz Kaşifi/)).toBeTruthy();
    expect(screen.getByTestId("hud-next").textContent).toMatch(/Baros Ustası unvanına 35 bağımsız puan kaldı/);
    expect(screen.getByTestId("hud-keys").textContent).toMatch(/0\/2/);
    expect(screen.getByTestId("hud-planets").textContent).toMatch(/1\/7/);
    expect(screen.getByTestId("hud-quests").textContent).toMatch(/0\/3/);
  });

  it("lists three quests, the first open one is the next step", () => {
    render(<UniversePage twin={eceTwin} />);
    expect(screen.getByTestId("quest-guide").className).toMatch(/quest--next/);
    expect(screen.getByTestId("quest-proof").dataset.done).toBe("false");
    expect(within(screen.getByTestId("quest-guide")).getByRole("link", { name: /Rehberli yolu tamamla/ })).toBeTruthy();
  });

  it("Kiko speaks as the student: learned, puzzling, and an honest note", () => {
    render(<UniversePage twin={eceTwin} />);
    expect(screen.getByTestId("twin-learned").textContent).toMatch(/Katı basıncı konusunu öğrendim/);
    expect(screen.getByTestId("twin-puzzling").textContent).toMatch(/kafama yatmıyor/);
    expect(screen.getByTestId("twin-story").textContent).toMatch(/Kiko tahmin yürütmez/);
  });
});

describe("profile pages", () => {
  it("student profile shows measured numbers, no inputs", () => {
    render(<StudentProfilePage twin={eceTwin} />);
    expect(screen.getByRole("heading", { level: 1, name: "Profilim" })).toBeTruthy();
    expect(screen.getByTestId("profile-topic-sivi_basinci").textContent).toMatch(/Tek başıma 35\/100 · yardımla 70\/100/);
    expect(screen.queryAllByRole("textbox")).toHaveLength(0);
  });

  it("teacher profile is a labelled demo identity with live counts", () => {
    const persona = { name: "Demo Öğretmen", initials: "DÖ", role: "Fen Bilimleri Öğretmeni", school: "8-A · Demo Okulu" };
    render(<TeacherProfilePage persona={persona} waiting={2} students={1} />);
    expect(screen.getByText("Demo hesabı")).toBeTruthy();
    expect(screen.getByTestId("teacher-waiting").textContent).toBe("2");
    expect(screen.getByTestId("teacher-students").textContent).toBe("1");
  });

  it("teacher profile says so while the student count is unknown", () => {
    const persona = { name: "Demo Öğretmen", initials: "DÖ", role: "r", school: "s" };
    render(<TeacherProfilePage persona={persona} waiting={0} students={undefined} />);
    expect(screen.getByTestId("teacher-students").textContent).toMatch(/alınamadı/);
  });
});
