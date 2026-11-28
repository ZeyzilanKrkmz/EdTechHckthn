import { http, HttpResponse } from "msw";
import { eceTwin } from "./data";

export const handlers = [
  http.get("/api/health", () => HttpResponse.json({ status: "ok" })),
  http.get("/api/twin/:studentId", ({ params }) =>
    params.studentId === eceTwin.student_id
      ? HttpResponse.json(eceTwin)
      : HttpResponse.json({ detail: "not_found" }, { status: 404 }),
  ),
];
