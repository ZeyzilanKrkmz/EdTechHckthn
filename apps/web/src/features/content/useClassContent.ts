import { useQueries, useQuery } from "@tanstack/react-query";
import { api } from "../../api/client";
import type { Topic } from "../../api/types";
import { type StudentRecs, shownContent } from "./classContent";

/**
 * Every student of the class and the recommendations each one is shown.
 * Uses the student screen's query key, so both views always agree and refresh together.
 */
export function useClassContent(topic: Topic) {
  const dashboard = useQuery({
    queryKey: ["teacher-dashboard", "class"],
    queryFn: ({ signal }) => api.getClassDashboard(signal),
  });
  const students = dashboard.data?.students ?? [];
  const recs = useQueries({
    queries: students.map((s) => ({
      queryKey: ["recommend", s.student_id, topic],
      queryFn: ({ signal }: { signal: AbortSignal }) =>
        api.recommend({ student_id: s.student_id, topic }, signal),
    })),
  });
  const perStudent: StudentRecs[] = students.map((student, i) => ({
    student,
    recs: recs[i]?.data?.recommendations ?? [],
  }));
  return {
    students,
    perStudent,
    all: shownContent(perStudent),
    isPending: dashboard.isPending || recs.some((q) => q.isPending),
    isError: dashboard.isError || recs.some((q) => q.isError),
    isFetching: dashboard.isFetching || recs.some((q) => q.isFetching),
    refetch: () => {
      void dashboard.refetch();
      recs.forEach((q) => void q.refetch());
    },
  };
}
