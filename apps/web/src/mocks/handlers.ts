import { http, HttpResponse } from "msw";
import type {
  ChatRequest,
  ChatResponse,
  EvaluateRequest,
  LearningEvidence,
  RecommendRequest,
  StudentTwin,
  TeacherDashboardResponse,
} from "../api/types";
import { eceTwin, mockRecommendations } from "./data";

/** Deterministic mock of the simulation state machine (per session). */
const STEPS: Omit<ChatResponse, "session_id" | "fallback_used">[] = [
  {
    kiko_message:
      "İlginç bir düşünce! Kabın şeklini bir kenara bırakalım. Barajda suyun derinliği arttıkça tabandaki basınca ne olur sence?",
    mood: "thinking",
    state: "depth_probe",
    performance_type: "independent",
  },
  {
    kiko_message:
      "Güzel gözlem! Peki aynı derinlikte, yoğunluğu daha büyük bir sıvı olsaydı basınç nasıl değişirdi?",
    mood: "curious",
    state: "density_transfer",
    performance_type: "independent",
  },
  {
    kiko_message: "Harika, bunu kendi cümlelerinle açıkladın. Değerlendirmeye hazırız!",
    mood: "happy",
    state: "ready_to_evaluate",
    performance_type: "independent",
  },
];

const sessions = new Map<string, number>();
const transcripts = new Map<string, string[]>();
let twin: StudentTwin = structuredClone(eceTwin);
let evidences: LearningEvidence[] = [];

/** Test/demo helper: back to Ece's initial state (mirrors POST /api/demo/reset). */
export function resetMockState(): void {
  sessions.clear();
  transcripts.clear();
  twin = structuredClone(eceTwin);
  evidences = [];
}

function dashboard(): TeacherDashboardResponse {
  const m = twin.topic_mastery.sivi_basinci;
  return {
    students: [
      {
        student_id: twin.student_id,
        name: twin.name,
        topic: "sivi_basinci",
        assisted_score: m.assisted_score,
        independent_score: m.independent_score,
        status: m.status,
        active_misconceptions: m.active_misconceptions,
        evidences,
      },
    ],
  };
}

export const handlers = [
  http.get("/api/health", () => HttpResponse.json({ status: "ok" })),
  http.get("/api/twin/:studentId", ({ params }) =>
    params.studentId === twin.student_id
      ? HttpResponse.json(twin)
      : HttpResponse.json({ detail: "not_found" }, { status: 404 }),
  ),
  http.post("/api/recommend", async ({ request }) => {
    const body = (await request.json()) as RecommendRequest;
    if (body.student_id !== twin.student_id) {
      return HttpResponse.json({ detail: "not_found" }, { status: 404 });
    }
    return HttpResponse.json({ recommendations: mockRecommendations });
  }),
  http.post("/api/simulation/chat", async ({ request }) => {
    const body = (await request.json()) as ChatRequest;
    if (!body.message?.trim()) {
      return HttpResponse.json({ detail: "empty_message" }, { status: 422 });
    }
    const step = Math.min(sessions.get(body.session_id) ?? 0, STEPS.length - 1);
    sessions.set(body.session_id, step + 1);
    transcripts.set(body.session_id, [...(transcripts.get(body.session_id) ?? []), body.message]);
    const res: ChatResponse = { ...STEPS[step], session_id: body.session_id, fallback_used: false };
    return HttpResponse.json(res);
  }),
  http.post("/api/simulation/evaluate", async ({ request }) => {
    const body = (await request.json()) as EvaluateRequest;
    const said = transcripts.get(body.session_id);
    if (!said || (sessions.get(body.session_id) ?? 0) < STEPS.length) {
      return HttpResponse.json({ detail: "not_ready" }, { status: 409 });
    }
    // idempotent per session, quote is taken verbatim from the transcript
    let evidence = evidences.find((e) => e.evidence_id === `ev_${body.session_id}`);
    if (!evidence) {
      evidence = {
        evidence_id: `ev_${body.session_id}`,
        student_id: twin.student_id,
        topic: "sivi_basinci",
        scenario_id: body.scenario_id,
        performance_type: "independent",
        misconception_resolved: true,
        resolved_tag: "sivi_basinci_kap_sekline_baglidir",
        confidence_delta: 35,
        student_quote: said[said.length - 1],
        ai_reasoning: "Öğrenci kap genişliği ile derinliği doğru ayırdı ve yoğunluğa geçiş yaptı.",
        teacher_flag: "ready_for_gaz_basinci",
      };
      evidences = [evidence, ...evidences];
      twin = {
        ...twin,
        topic_mastery: {
          sivi_basinci: {
            ...twin.topic_mastery.sivi_basinci,
            independent_score: 70,
            status: "mastered",
            active_misconceptions: [],
          },
        },
        kiko_state: { ...twin.kiko_state, mood: "happy" },
      };
    }
    return HttpResponse.json({ evidence, twin });
  }),
  http.get("/api/teacher/dashboard", () => HttpResponse.json(dashboard())),
  http.post("/api/demo/reset", () => {
    resetMockState();
    return HttpResponse.json({ status: "ok" });
  }),
];
