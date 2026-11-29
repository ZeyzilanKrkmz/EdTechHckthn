import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useRef, useState } from "react";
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
import { clearChatSession, loadChatSession, saveChatSession } from "./chatSession";
import { KIKO_OPENING, OPENING_MESSAGE, SCENARIO_ID } from "./scenario";

export interface ChatMessage {
  id: number;
  role: "student" | "kiko";
  text: string;
}

export const INTRO = KIKO_OPENING;

export type SendFailure = "timeout" | "error" | null;

export function useKikoChat(studentId: string) {
  const queryClient = useQueryClient();
  // Server-assigned: the first chat request omits it, later ones reuse the returned id.
  // A conversation in progress survives reloads and portal switches (sessionStorage, per student).
  const [restored] = useState(() => loadChatSession(studentId));
  const sessionId = useRef<string | null>(restored?.sessionId ?? null);
  const nextId = useRef((restored?.messages.reduce((max, m) => Math.max(max, m.id), -1) ?? -1) + 1);
  const sendingRef = useRef(false);
  const startedRef = useRef(Boolean(restored && restored.messages.length > 0));
  const [opening, setOpening] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>(restored?.messages ?? []);
  const [mood, setMood] = useState<KikoMood | null>(null);
  const [state, setState] = useState<SimState>(restored?.state ?? "misconception_present");
  const [performance, setPerformance] = useState<PerformanceType>(restored?.performance ?? "independent");
  const [fallbackUsed, setFallbackUsed] = useState(restored?.fallbackUsed ?? false);
  const [failedText, setFailedText] = useState<string | null>(null);
  const [failure, setFailure] = useState<SendFailure>(null);
  const [scoreChange, setScoreChange] = useState<{ before: number | null; after: number } | null>(
    restored?.scoreChange ?? null,
  );
  // Reading the outcome from the evidence, never from the state: `ready_to_evaluate` does not mean "solved".
  // null = unknown (older stored session): the screen then keeps the neutral-positive wording it had before.
  const [resolved, setResolved] = useState<boolean | null>(restored?.resolved ?? null);
  // The sentence the backend recorded as evidence (`evidence.student_quote`), shown on the closing card.
  const [evidenceQuote, setEvidenceQuote] = useState<string | null>(restored?.evidenceQuote ?? null);
  const [restoredCompleted, setRestoredCompleted] = useState(restored?.completed ?? false);
  // The stored session no longer exists on the server (demo reset, server restart): the task restarted.
  const [restarted, setRestarted] = useState(false);
  const restartRef = useRef<() => void>(() => {});

  const evaluation = useMutation<EvaluateResponse, ApiError, void>({
    mutationFn: () => {
      if (!sessionId.current) throw new ApiError(409, "no_session");
      return api.evaluate({ session_id: sessionId.current, student_id: studentId });
    },
    onError: (err) => {
      if (err.status === 404) restartRef.current();
    },
    onSuccess: (res) => {
      // Server state changed: refresh scores/map and the teacher's evidence list.
      const previous = queryClient.getQueryData<StudentTwin>(["twin", studentId]);
      setScoreChange({
        // unknown when the twin is not cached: the UI then shows only the new score
        before: previous ? masteryOf(previous).independent_score : null,
        after: masteryOf(res.twin).independent_score,
      });
      setResolved(res.evidence.misconception_resolved);
      setEvidenceQuote(res.evidence.student_quote);
      queryClient.setQueryData(["twin", studentId], res.twin);
      void queryClient.invalidateQueries({ queryKey: ["teacher-dashboard"] });
      // the recommendations depend on the new score: refetch so "Sana Önerilenler" is not stale
      void queryClient.invalidateQueries({ queryKey: ["recommend", studentId] });
      setMood("happy");
    },
  });

  // once the student used the starter help the task is assisted for the rest of the session (K-026 b)
  const assistedRef = useRef(restored?.performance === "assisted");

  const mutation = useMutation<ChatResponse, ApiError, string>({
    mutationFn: (message) =>
      api.chat({
        session_id: sessionId.current,
        student_id: studentId,
        scenario_id: SCENARIO_ID,
        message,
        performance_type: assistedRef.current ? "assisted" : "independent",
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
      // 404: the session is gone on the server (demo reset). Retrying cannot work: start over.
      if (err.status === 404) {
        restartRef.current();
        return;
      }
      // The student never loses the task: keep their text, offer a retry.
      setFailedText(message);
      setFailure(err.kind === "timeout" ? "timeout" : "error");
      setMood("concerned");
    },
    onSettled: () => {
      sendingRef.current = false;
    },
  });

  /**
   * Starts the mission: asks the backend for Kiko's opening ("Başlayalım!"). It is not a student message
   * and shows no student bubble. If it fails, the built-in opening is used so the task is never blocked.
   */
  const start = useCallback(async () => {
    if (startedRef.current) return;
    startedRef.current = true;
    sendingRef.current = true;
    setOpening(true);
    try {
      const res = await api.chat({
        session_id: null,
        student_id: studentId,
        scenario_id: SCENARIO_ID,
        message: OPENING_MESSAGE,
        performance_type: "independent",
      });
      sessionId.current = res.session_id;
      setMessages([{ id: nextId.current++, role: "kiko", text: res.reply.text }]);
      setMood(res.kiko_mood);
      setState(res.state);
      setFallbackUsed(res.fallback_used);
    } catch {
      setMessages([{ id: nextId.current++, role: "kiko", text: KIKO_OPENING }]);
    } finally {
      sendingRef.current = false;
      setOpening(false);
    }
  }, [studentId]);

  /** The server lost the session: forget the stored one and open a fresh conversation. */
  const restart = useCallback(() => {
    clearChatSession(studentId);
    sessionId.current = null;
    assistedRef.current = false;
    startedRef.current = false;
    setMessages([]);
    setState("misconception_present");
    setPerformance("independent");
    setFallbackUsed(false);
    setScoreChange(null);
    setResolved(null);
    setEvidenceQuote(null);
    setRestoredCompleted(false);
    setFailedText(null);
    setFailure(null);
    setMood("curious");
    setRestarted(true);
    evaluation.reset();
    void start();
  }, [studentId, start, evaluation]);
  useEffect(() => {
    restartRef.current = restart;
  }, [restart]);

  const send = useCallback(
    (raw: string, isRetry = false, usedHelp = false) => {
      const text = raw.trim();
      if (!text || sendingRef.current) return false;
      sendingRef.current = true;
      if (usedHelp) assistedRef.current = true;
      if (!isRetry) {
        setMessages((m) => [...m, { id: nextId.current++, role: "student", text }]);
      }
      setFailure(null);
      setRestarted(false);
      setMood("thinking");
      mutation.mutate(text);
      return true;
    },
    [mutation],
  );

  const completed = evaluation.isSuccess || restoredCompleted;

  useEffect(() => {
    if (messages.length === 0) return;
    saveChatSession(studentId, {
      sessionId: sessionId.current,
      messages,
      state,
      performance,
      fallbackUsed,
      completed,
      scoreChange,
      resolved,
      evidenceQuote,
    });
  }, [studentId, messages, state, performance, fallbackUsed, completed, scoreChange, resolved, evidenceQuote]);

  const retry = useCallback(() => {
    if (failedText) send(failedText, true);
  }, [failedText, send]);

  return {
    messages,
    start,
    send,
    retry,
    isOpening: opening,
    isSending: mutation.isPending || opening,
    failure,
    /** The server lost the session and the task started over: tell the student once. */
    restarted,
    mood,
    state,
    performance,
    fallbackUsed,
    scoreChange,
    resolved,
    evidenceQuote,
    done: state === "ready_to_evaluate" || state === "completed",
    evaluation: {
      isPending: evaluation.isPending,
      isError: evaluation.isError,
      isSuccess: completed,
      /** Explicit student action: the evidence is only created when the student asks for it. */
      run: () => evaluation.mutate(),
      retry: () => evaluation.mutate(),
    },
  };
}

export type KikoChatApi = ReturnType<typeof useKikoChat>;
