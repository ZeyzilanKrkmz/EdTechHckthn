import { useQuery } from "@tanstack/react-query";
import { api } from "../../api/client";
import type { Topic } from "../../api/types";

export function useRecommendations(studentId: string, topic: Topic) {
  return useQuery({
    queryKey: ["recommend", studentId, topic],
    enabled: studentId.length > 0,
    queryFn: ({ signal }) => api.recommend({ student_id: studentId, topic }, signal),
  });
}
