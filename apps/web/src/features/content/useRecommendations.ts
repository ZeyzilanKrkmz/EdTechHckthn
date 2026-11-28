import { useQuery } from "@tanstack/react-query";
import { api } from "../../api/client";

export function useRecommendations(studentId: string, topic: string) {
  return useQuery({
    queryKey: ["recommend", studentId, topic],
    queryFn: ({ signal }) => api.recommend({ student_id: studentId, topic }, signal),
  });
}
