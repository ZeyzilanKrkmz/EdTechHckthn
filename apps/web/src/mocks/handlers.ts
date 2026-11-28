import { http, HttpResponse } from "msw";
import type { ChatRequest, ChatResponse, RecommendRequest } from "../api/types";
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

export const handlers = [
  http.get("/api/health", () => HttpResponse.json({ status: "ok" })),
  http.get("/api/twin/:studentId", ({ params }) =>
    params.studentId === eceTwin.student_id
      ? HttpResponse.json(eceTwin)
      : HttpResponse.json({ detail: "not_found" }, { status: 404 }),
  ),
  http.post("/api/recommend", async ({ request }) => {
    const body = (await request.json()) as RecommendRequest;
    if (body.student_id !== eceTwin.student_id) {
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
    const res: ChatResponse = { ...STEPS[step], session_id: body.session_id, fallback_used: false };
    return HttpResponse.json(res);
  }),
];
