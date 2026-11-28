import { useQuery } from "@tanstack/react-query";
import { api } from "../../api/client";

export const DEMO_STUDENT_ID = "stu_ece_8a";

export function useTwin(studentId: string = DEMO_STUDENT_ID) {
  return useQuery({
    queryKey: ["twin", studentId],
    queryFn: ({ signal }) => api.getTwin(studentId, signal),
  });
}
