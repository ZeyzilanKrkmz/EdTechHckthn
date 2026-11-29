import type { Recommendation, StudentTwin } from "../../api/types";

/** Props shared by the student pages that only need the twin. */
export interface StudentPageProps {
  twin: StudentTwin;
}

/**
 * Recommendations are loaded once by StudentExperience and handed down:
 * pages never call the API themselves.
 */
export interface RecommendationsState {
  recommendations: readonly Recommendation[];
  isPending: boolean;
  isError: boolean;
  isFetching: boolean;
  refetch: () => void;
}
