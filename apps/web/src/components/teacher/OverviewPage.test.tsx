import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import type { TeacherDashboardResponse, TeacherStudentCard } from "../../api/types";
import { eceTwin } from "../../mocks/data";
import { OverviewPage } from "./OverviewPage";

afterEach(cleanup);

function card(id: string, name: string): TeacherStudentCard {
  return { student_id: id, name, grade: eceTwin.grade, topic_mastery: eceTwin.topic_mastery, evidences: [] };
}

function classOf(n: number): TeacherDashboardResponse {
  const students = [card(eceTwin.student_id, "Ece"), ...Array.from({ length: n - 1 }, (_, i) => card(`stu_${i}`, `Öğrenci ${i}`))];
  return { generated_at: "2026-11-29T10:00:00Z", ai_disclaimer: "AI yalnızca öneri verir.", students };
}

describe("overview over the whole class", () => {
  it("counts all 24 students, keeps Ece as the one full card and lists the other 23 compactly", () => {
    render(<OverviewPage data={classOf(24)} />);
    expect(within(screen.getByLabelText("Sınıf özeti")).getByText("24")).toBeTruthy();
    expect(screen.getAllByTestId("score-independent")).toHaveLength(1);
    expect(screen.getByRole("heading", { name: /^Ece · / })).toBeTruthy();
    expect(within(screen.getByTestId("class-roster")).getAllByRole("listitem")).toHaveLength(23);
  });

  it("puts Ece first even when the class lists her later", () => {
    const data = classOf(3);
    const reordered = { ...data, students: [...data.students.slice(1), data.students[0]] };
    render(<OverviewPage data={reordered} />);
    expect(screen.getByRole("heading", { name: /^Ece · / })).toBeTruthy();
    expect(screen.queryByTestId(`roster-${eceTwin.student_id}`)).toBeNull();
  });

  it("with only the demo student there is no roster", () => {
    render(<OverviewPage data={classOf(1)} />);
    expect(screen.queryByTestId("class-roster")).toBeNull();
    expect(screen.getAllByTestId("score-independent")).toHaveLength(1);
  });

  it("falls back to the first student when the demo student is not in the class", () => {
    const data = classOf(3);
    render(<OverviewPage data={{ ...data, students: data.students.slice(1) }} />);
    expect(screen.getByRole("heading", { name: /^Öğrenci 0 · / })).toBeTruthy();
  });
});
