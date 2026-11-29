import type { Recommendation, TeacherStudentCard } from "../../api/types";
import { studentRecommendations } from "./policy";

/** One content item as the teacher sees it: what students are actually shown, and to whom. */
export interface ShownContent {
  rec: Recommendation;
  students: { id: string; name: string }[];
}

export interface StudentRecs {
  student: Pick<TeacherStudentCard, "student_id" | "name">;
  recs: readonly Recommendation[];
}

/**
 * Teacher view of student recommendations: only what students really see (the same rule as the
 * student screen, `studentRecommendations`), grouped by content. Hidden items are not listed.
 * Most widely shown first, then by score.
 */
export function shownContent(perStudent: readonly StudentRecs[]): ShownContent[] {
  const byId = new Map<string, ShownContent>();
  for (const { student, recs } of perStudent) {
    for (const rec of studentRecommendations(recs)) {
      const entry = byId.get(rec.content.content_id);
      const who = { id: student.student_id, name: student.name };
      if (!entry) byId.set(rec.content.content_id, { rec, students: [who] });
      else {
        entry.students.push(who);
        if (rec.score > entry.rec.score) entry.rec = rec;
      }
    }
  }
  return [...byId.values()].toSorted(
    (a, b) =>
      b.students.length - a.students.length ||
      b.rec.score - a.rec.score ||
      a.rec.content.content_id.localeCompare(b.rec.content.content_id),
  );
}
