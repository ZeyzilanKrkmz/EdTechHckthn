import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useCallback, useRef, useState } from "react";
import { api, ApiError } from "../../api/client";
import type {
  ChatResponse,
  EvaluateResponse,
  KikoMood,
  PerformanceType,
  SimState,
  StudentTwin,
} from "../../api/types";
import { masteryOf } from "../twin/mastery";
import { SCENARIO_ID } from "./scenario";

export interface ChatMessage {
  id: number;
  role: "student" | "kiko";
  text: string;
}

export const INTRO =
  "Merhaba kaşif! Bir denizaltı için hangisi daha riskli: dar ama 50 metre derin A Kuyusu mu, geniş ama 10 metre derin ve daha fazla su içeren B Gölü mü? Tahminin ne ve neden?";

export type SendFailure = "timeout" | "error" | null;

export function useKikoChat(studentId: string) {
  const queryClient = useQueryClient();
  // Server-assigned: the first chat request omits it, later ones reuse the returned id.
  const sessionId = useRef<string | null>(null);
  const nextId = useRef(1);
  const sendingRef = useRef(false);
  const [messages, setMessages] = useState<ChatMessage[]>([
    { id: 0, role: "kiko", text: INTRO },
  ]);
  const [mood, setMood] = useState<KikoMood | null>(null);
  const [state, setState] = useState<SimState>("misconception_present");
  const [performance, setPerformance] = useState<PerformanceType>("independent");
  const [fallbackUsed, setFallbackUsed] = useState(false);
  const [failedText, setFailedText] = useState<string | null>(null);
  const [failure, setFailure] = useState<SendFailure>(null);
  const [scoreChange, setScoreChange] = useState<{ before: number | null; after: number } | null>(null);

  const evaluation = useMutation<EvaluateResponse, ApiError, void>({
    mutationFn: () => {
      if (!sessionId.current) throw new ApiError(409, "no_session");
      return api.evaluate({ session_id: sessionId.current, student_id: studentId });
    },
    onSuccess: (res) => {
      // Server state changed: refresh scores/map and the teacher's evidence list.
      const previous = queryClient.getQueryData<StudentTwin>(["twin", studentId]);
      setScoreChange({
        // unknown when the twin is not cached: the UI then shows only the new score
        before: previous ? masteryOf(previous).independent_score : null,
        after: masteryOf(res.twin).independent_score,
      });
      queryClient.setQueryData(["twin", studentId], res.twin);
      void queryClient.invalidateQueries({ queryKey: ["teacher-dashboard"] });
      setMood("happy");
    },
  });

  const mutation = useMutation<ChatResponse, ApiError, string>({
    mutationFn: (message) =>
      api.chat({
        session_id: sessionId.current,
        student_id: studentId,
        scenario_id: SCENARIO_ID,
        message,
        performance_type: "independent",
      }),
    onSuccess: (res) => {
      sessionId.current = res.session_id;
      setMessages((m) => [...m, { id: nextId.current++, role: "kiko", text: res.reply.text }]);
      setMood(res.kiko_mood);
      setState(res.state);
      setPerformance(res.performance_type);
      setFallbackUsed((prev) => prev || res.fallback_used);
      setFailedText(null);
      setFailure(null);
    },
    onError: (err, message) => {
      // The student never loses the task: keep their text, offer a retry.
      setFailedText(message);
      setFailure(err.kind === "timeout" ? "timeout" : "error");
      setMood("concerned");
    },
    onSettled: () => {
      sendingRef.current = false;
    },
  });

  const send = useCallback(
    (raw: string, isRetry = false) => {
      const text = raw.trim();
      if (!text || sendingRef.current) return false;
      sendingRef.current = true;
      if (!isRetry) {
        setMessages((m) => [...m, { id: nextId.current++, role: "student", text }]);
      }
      setFailure(null);
      setMood("thinking");
      mutation.mutate(text);
      return true;
    },
    [mutation],
  );

  const retry = useCallback(() => {
    if (failedText) send(failedText, true);
  }, [failedText, send]);

  return {
    messages,
    send,
    retry,
    isSending: mutation.isPending,
    failure,
    mood,
    state,
    performance,
    fallbackUsed,
    scoreChange,
    done: state === "ready_to_evaluate" || state === "completed",
    evaluation: {
      isPending: evaluation.isPending,
      isError: evaluation.isError,
      isSuccess: evaluation.isSuccess,
      /** Explicit student action: the evidence is only created when the student asks for it. */
      run: () => evaluation.mutate(),
      retry: () => evaluation.mutate(),
    },
  };
}

export type KikoChatApi = ReturnType<typeof useKikoChat>;
