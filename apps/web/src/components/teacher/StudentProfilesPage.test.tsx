import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { eceTwin } from "../../mocks/data";
import { StudentProfilesPage } from "./StudentProfilesPage";

afterEach(cleanup);

describe("student profile page (contract v2, read-only)", () => {
  it("shows the measured profile and says scores are not typed in", () => {
    render(<StudentProfilesPage twin={eceTwin} />);
    expect(screen.getByText(/elle girilmez/)).toBeTruthy();
    expect(screen.getByRole("heading", { name: /Ece · mevcut profil/ })).toBeTruthy();
    expect(screen.getByText(/bağımsız 35\/100/)).toBeTruthy();
  });

  it("has no input fields because the contract has no teacher-entered profile", () => {
    render(<StudentProfilesPage twin={eceTwin} />);
    expect(screen.queryAllByRole("textbox")).toHaveLength(0);
    expect(screen.queryByRole("button", { name: "Taslağı kontrol et" })).toBeNull();
  });

  it("shows an empty state without a twin", () => {
    render(<StudentProfilesPage twin={undefined} />);
    expect(screen.getByText(/henüz yok/)).toBeTruthy();
  });
});
