import type { StudentTwin, TeacherStudentCard, Topic, TopicMastery } from "../../api/types";

/** Topic the demo simulation (Derin Deniz) is about. */
export const FOCUS_TOPIC: Topic = "sivi_basinci";

/** A topic the contract omits (Partial record) is treated as not started. */
export const NOT_STARTED: TopicMastery = {
  assisted_score: 0,
  independent_score: 0,
  status: "foggy",
  active_misconceptions: [],
};

export function masteryOf(
  source: Pick<StudentTwin | TeacherStudentCard, "topic_mastery">,
  topic: Topic = FOCUS_TOPIC,
): TopicMastery {
  return source.topic_mastery[topic] ?? NOT_STARTED;
}
