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
import { SCENARIO_ID } from "./scenario";

export interface ChatMessage {
  id: number;
  role: "student" | "kiko";
  text: string;
}

export const INTRO =
  "Derin Deniz Üssü'nde baraj duvarı en altta neden daha kalın yapılır? Sence kapların şekli mi, yoksa başka bir şey mi önemli?";

export type SendFailure = "timeout" | "error" | null;

export function useKikoChat(studentId: string) {
  const queryClient = useQueryClient();
  const sessionId = useRef(crypto.randomUUID());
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
  const [scoreChange, setScoreChange] = useState<{ before: number; after: number } | null>(null);

  const evaluation = useMutation<EvaluateResponse, ApiError, void>({
    mutationFn: () =>
      api.evaluate({
        session_id: sessionId.current,
        student_id: studentId,
        scenario_id: SCENARIO_ID,
      }),
    onSuccess: (res) => {
      // Server state changed: refresh scores/map and the teacher's evidence list.
      const previous = queryClient.getQueryData<StudentTwin>(["twin", studentId]);
      setScoreChange({
        before: previous?.topic_mastery.sivi_basinci.independent_score ?? 0,
        after: res.twin.topic_mastery.sivi_basinci.independent_score,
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
      }),
    onSuccess: (res) => {
      setMessages((m) => [...m, { id: nextId.current++, role: "kiko", text: res.kiko_message }]);
      setMood(res.mood);
      setState(res.state);
      setPerformance(res.performance_type);
      setFallbackUsed((prev) => prev || res.fallback_used);
      setFailedText(null);
      setFailure(null);
      if (res.state === "ready_to_evaluate") evaluation.mutate();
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
      retry: () => evaluation.mutate(),
    },
  };
}

export type KikoChatApi = ReturnType<typeof useKikoChat>;
