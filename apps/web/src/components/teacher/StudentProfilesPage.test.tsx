import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { eceTwin } from "../../mocks/data";
import { StudentProfilesPage } from "./StudentProfilesPage";

afterEach(cleanup);

const submit = () => fireEvent.click(screen.getByRole("button", { name: "Taslağı kontrol et" }));

describe("student profile form", () => {
  it("shows the current profile and says scores are not typed in", () => {
    render(<StudentProfilesPage twin={eceTwin} />);
    expect(screen.getByText(/elle girilmez/)).toBeTruthy();
    expect(screen.getByRole("heading", { name: /Ece · mevcut profil/ })).toBeTruthy();
    expect(screen.queryByLabelText(/skor/i)).toBeNull();
  });

  it("shows field errors on an empty submit and builds no draft", () => {
    render(<StudentProfilesPage twin={eceTwin} />);
    submit();
    expect(screen.getByLabelText("Öğrencinin adı").getAttribute("aria-invalid")).toBe("true");
    expect(screen.getAllByRole("alert").length).toBeGreaterThanOrEqual(3);
    expect(screen.queryByTestId("profile-draft")).toBeNull();
  });

  it("builds a draft for valid input and says it is not saved", () => {
    render(<StudentProfilesPage twin={eceTwin} />);
    fireEvent.change(screen.getByLabelText("Öğrencinin adı"), { target: { value: "Deniz" } });
    fireEvent.change(screen.getByLabelText(/Dikkat süresi/), { target: { value: "7" } });
    const formats = screen.getByRole("group", { name: "Tercih ettiği içerik türleri" });
    fireEvent.click(within(formats).getByRole("checkbox", { name: "Kısa video" }));
    submit();
    const draft = screen.getByTestId("profile-draft");
    expect(within(draft).getByText(/Taslak hazır: Deniz/)).toBeTruthy();
    expect(within(draft).getByText(/henüz kaydedilmedi/)).toBeTruthy();
  });

  it("clears the form", () => {
    render(<StudentProfilesPage twin={eceTwin} />);
    fireEvent.change(screen.getByLabelText("Öğrencinin adı"), { target: { value: "Deniz" } });
    fireEvent.click(screen.getByRole("button", { name: "Formu temizle" }));
    expect((screen.getByLabelText("Öğrencinin adı") as HTMLInputElement).value).toBe("");
  });
});
