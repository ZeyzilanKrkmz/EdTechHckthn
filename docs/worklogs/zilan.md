# Zilan worklog

## ZILAN-GAM-01 - Frontend skeleton and design tokens

Status: done (pending PR)

### Assumptions
- Figma link not provided, so no Figma context was used; tokens are original (src/styles/tokens.css).
- The `ui-project-map` / `ui-review` workflows are not installed in this environment. The repo was empty, so the project map is the structure below, and review was done manually plus Playwright/axe.
- MSW and TanStack Query were added at the user's explicit request (not in AGENTS.md locked list; they do not replace any locked choice).

### Delivered
- apps/web: Vite + React + TS, student/teacher view switch (state, no router)
- Tokens: color, spacing, typography, radius, motion, layout + prefers-reduced-motion
- API: `KikoApi` interface, HTTP client, MSW handlers for /api/health and /api/twin/:id (Ece, 35 independent score)
- TanStack Query hook `useTwin`; loading / error / retry states
- A failing mock worker never blocks rendering

### Verification
- `npm run build`: pass
- `npm run lint` (oxlint): pass
- `npm run test:e2e` (Playwright + axe): 9 passed (360/768/1440 no overflow, reduced motion, error+retry, axe both views, no console errors)

### Integration notes
- CROSS_TEAM_REQUEST (Zeynep): once `src/types/generated.ts` exists, replace `src/api/types.ts` imports.
- Playwright specs live in apps/web/e2e (not tests/frontend) because module resolution needs apps/web/node_modules.
- Set VITE_USE_MOCK=false and VITE_API_BASE_URL to use the real backend.

## ZILAN-GAM-02 - Baros Planet map

Status: done (pending PR)

### Assumptions
- StudentTwin only carries `sivi_basinci`. Zones are mapped to topics in order (kati -> sivi -> gaz). Topics without data are inferred from the learning path: before the furthest known zone = mastered; after it = available only if the previous zone is mastered, else locked_foggy. No zone state is hard-coded.
- "Derin Deniz fog lifts after success": fog is light haze while needs_simulation, removed when mastered. Summit Camp fog lifts when Derin Deniz is mastered (extra: becomes "available").
- CROSS_TEAM_REQUEST (Zeynep/Gizem): add `kati_basinci` / `gaz_basinci` to demo StudentTwin if per-zone data is wanted instead of inference.

### Delivered
- `features/baros/zones.ts` (pure `deriveZones`), `components/student/BarosMap.tsx` + css
- Non-color indicators: icon + text label per status; dashed border for the active zone; `aria-current="location"` for Kiko's zone
- Fog overlay animated with Motion (`MotionConfig reducedMotion="user"`)

### Verification
- `npm test` (vitest): 5 passed (derivation, mastery transition, no mutation, rerender on status change, text+icon)
- `npm run build`, `npm run lint`: pass
- `npm run test:e2e`: 11 passed (incl. axe, fog lifted on mastered response)
- Visual check at 360 and 1440 px via screenshot

## ZILAN-GAM-03 - Kiko mascot and mood states

Status: done (pending PR)

### Assumptions
- Mascot is original inline SVG + CSS (no external asset, no license risk). Mood values come only from `StudentTwin.kiko_state.mood`.
- Animations use transform/opacity only (compositor friendly) and `pointer-events: none` on the SVG so it never blocks task taps. Global reduced-motion rule stops them.

### Delivered
- `components/KikoMascot.tsx` + css, `features/kiko/moods.ts` (labels)
- Four moods: curious (raised brow, tilt), thinking (looking up, pulsing dots), happy (arc eyes, bounce), concerned (worried brows, sweat drop, small shake)
- Every mood has a text label and an accessible name (not expressed by face alone)

### Verification
- `npm test`: 10 passed; `npm run build`, `npm run lint`: pass
- `npm run test:e2e`: 15 passed (mood read from API response for all four moods, axe, no console errors)
- Visual contact sheet of four moods reviewed; concerned brows fixed after it looked angry

## ZILAN-GAM-04 - Content-Twin cards and simulation chat

Status: done (pending PR)

### Assumptions (ASSUMED contracts, CROSS_TEAM_REQUEST to Zeynep)
AGENTS.md locks only ContentTwin. The following shapes are assumed in `src/api/types.ts` and mocked with MSW:
- `POST /api/recommend` body `{student_id, topic}` -> `{recommendations: [{content: ContentTwin, score, why, matched_signals[]}]}` (why/matched_signals per ZEYNEP-BE-03)
- `POST /api/simulation/chat` body `{session_id, student_id, scenario_id, message}` -> `{session_id, kiko_message, mood, state, performance_type, fallback_used}`; `state` = misconception_present | depth_probe | density_transfer | ready_to_evaluate | completed
- Mock and real API share the `KikoApi` interface (`src/api/client.ts`); MSW intercepts the same fetch calls.
- Chat timeout is `VITE_CHAT_TIMEOUT_MS` (default 8000).
- Evaluate call (`/api/simulation/evaluate`) is not wired yet; at `ready_to_evaluate` the chat shows a completion note. Teacher evidence view is ZILAN-GAM-05.

### Delivered
- `ContentCards` / `RecommendationCard`: visible "Neden bu içerik?", duration, format, difficulty, source, matched-signal chips, "Destekli görev" tag; loading, error+retry, empty states
- `KikoChat` + `useKikoChat`: separate student/Kiko bubbles, task label (Bağımsız/Destekli görev), fallback badge when `fallback_used`, "Kiko düşünüyor" state
- Double-submit guard (ref + disabled input/button)
- Timeout/network failure: student's text is kept, retry sends the same message once (no duplicate bubble); recommendation failure never blocks the chat
- Kiko mascot mood follows chat responses (thinking while sending, concerned on failure)

### Bug found by e2e
- `useEffect(() => onMoodChange?.(...))` returned a value and crashed the tree on unmount (`destroy is not a function`) when switching to the teacher view. Fixed with block-bodied effects; e2e now asserts no console errors through a full chat + view switch.

### Verification
- `npm test`: 17 passed (timeout/network/http error mapping, double submit, role separation, retry, fallback badge)
- `npm run build`, `npm run lint`: pass
- `npm run test:e2e`: 23 passed (full Ece chat, card fields, double click = 1 request, failure + retry, axe, no overflow at 360/768/1440)
- Visual check by screenshot (1000px full page)

## ZILAN-GAM-03 addendum - project-provided mascot

- The user provided the platform mascot (`assests/mascot/Kiko.jpeg`, purple dragon, 360x360 JPEG). Copied (not moved) to `apps/web/src/assets/mascot/kiko.jpeg`; the SVG mascot was replaced by this asset, which AGENTS.md allows ("proje tarafından sağlanan lisanslı asset").
- The artwork has one pose, so mood is shown by motion + an overlay badge (?, dots, sparkles, sweat drop) + visible text label. Mood still comes from the API contract. White JPEG background is framed as a round avatar.
- LICENSE NOTE: the file looks like stock art. Please confirm its license before a public demo. The root `assests/` folder (typo kept as provided) is not committed.

## ZILAN-GAM-05 - Teacher panel (human-in-the-loop evidence)

Status: done (pending PR)

### Assumptions (user approved the earlier assumed contracts)
- `GET /api/teacher/dashboard` -> `{students: [{student_id, name, topic, assisted_score, independent_score, status, active_misconceptions, evidences: LearningEvidence[]}]}` (ASSUMED)
- `POST /api/simulation/evaluate` body `{session_id, student_id, scenario_id}` -> `{evidence: LearningEvidence, twin: StudentTwin}` (ASSUMED); the frontend calls it automatically when chat reaches `ready_to_evaluate`.
- Evidence state: "needs_review" when assisted, unresolved, or `teacher_flag === "needs_review"`; otherwise "AI suggests resolved". Wording never states a final verdict.

### Delivered
- Teacher panel: always-visible notice that AI output is a suggestion and one evidence is not mastery; assisted vs independent score shown separately with explanations
- Evidence card: `student_quote` and `ai_reasoning` side by side (stacked under 768 px), icon + text state, suggested confidence delta, suggested teacher flag; empty / suggests-resolved / needs-review / loading / error+retry states
- Live update with no reload: evaluate success sets the twin in the query cache (score 35 -> 70, Deep Sea fog lifts) and invalidates the dashboard query, so the teacher tab shows the new card
- MSW mock is stateful (evidence quote copied verbatim from the transcript, idempotent per session) and exposes `POST /api/demo/reset`
- "Demoyu sıfırla" button in the teacher panel calls `resetDemo` (Ece flow step 14); e2e checks scores return to 35 and evidence list is empty

### Bugs fixed on the way
- Chat log used `scrollIntoView`, which scrolled the whole page to the chat on load. Now only the log container scrolls; e2e asserts `scrollY === 0`.

### Verification
- `npm test`: 23 passed; `npm run build`, `npm run lint`: pass
- `npm run test:e2e`: 29 passed (full flow student -> teacher without reload, empty state, AI notice, axe on teacher panel with evidence, no overflow at 360/768/1440 for both views, no console errors)
- Visual check by screenshot at 1100 px

## ZILAN-GAM-06 - Frontend verification and delivery

Status: done (pending PR; PR/push waits for the user's go-ahead)

### Screens (apps/web, http://127.0.0.1:5173)
1. Student: Kiko mascot (project asset + mood badge), scores, Baros map, recommendation cards, Kiko chat
2. Teacher: AI-suggestion notice, separate independent/assisted scores, evidence card (quote next to AI reasoning), empty / needs-review / error states, demo reset

### Fixes made during verification
- Replaced text glyphs/emoji (check, warning, lock, arrow) in BarosMap and ContentCards with one decorative inline SVG `Icon` (consistent rendering; meaning is still carried by text)
- Chat textarea is now `readOnly` while a reply is pending instead of `disabled`, so keyboard focus is not lost
- Chat log is a scrollable region: added `tabIndex=0` (axe: scrollable-region-focusable)

### Verification (all run, all green)
- `npx tsc -b`, `npm run lint` (oxlint): 0 errors, 0 warnings
- `npm test` (vitest): 23 passed
- `npm run build`: pass
- `npm run test:e2e` (Playwright + axe): 38 passed
  - full demo (chat -> evaluate -> teacher card -> reset) with no page reload
  - 360 / 768 / 1024 / 1440 px: no horizontal overflow, axe 0 violations and no console errors on student view, after chat, and teacher view
  - keyboard-only completion of the whole task, visible focus ring, touch targets >= 44 px
  - prefers-reduced-motion: animation duration ~0, task still completes
  - timeout/network failure, retry, double click = one request, recommend failure does not block chat
- Screenshot review at 360 / 1024 / 1100 / 1440 px
- Not done: no real backend was available, so only the MSW mock was exercised; no real screen-reader pass (axe only)

### Integration notes for other agents
- CROSS_TEAM_REQUEST (Zeynep): confirm shapes for `/api/recommend`, `/api/simulation/chat`, `/api/simulation/evaluate` (`{evidence, twin}`), `/api/teacher/dashboard`, `/api/demo/reset` (see `src/api/types.ts`), then provide `src/types/generated.ts`
- CROSS_TEAM_REQUEST (Zeynep/Gizem): demo twin has only `sivi_basinci`; Baros infers the other zones. Add `kati_basinci` / `gaz_basinci` if real per-zone data is wanted
- To use the real backend: `VITE_USE_MOCK=false` and `VITE_API_BASE_URL=<url>`; chat/evaluate timeout via `VITE_CHAT_TIMEOUT_MS`
- Mascot license must be confirmed before a public demo (see GAM-03 addendum)
- Playwright specs live in `apps/web/e2e` (module resolution), not `tests/frontend`

## ZILAN-GAM-06 addendum - separate portals with sidebars (user request)

Status: done (pending PR)

### Change
The single page with a top Öğrenci/Öğretmen switch was replaced by two portals, each with a left sidebar. Hash routes keep tabs deep-linkable without a router dependency.

Student portal (`#/ogrenci/...`, nav "Öğrenci menüsü"):
- Ana Sayfa (greeting, scores, "Sıradaki görevin") - `ana-sayfa`
- Gezegenim (Baros map) - `gezegenim`
- Görevlerim (Kiko chat, "Derin Deniz Görevi") - `gorevlerim`
- Sana Önerilenler (content cards with "Neden bu içerik?") - `oneriler`
- Kiko stays in the sidebar on every tab; chat state lives in the portal, so the conversation survives tab changes

Teacher portal (`#/ogretmen/...`, nav "Öğretmen menüsü"):
- Genel Bakış (AI notice, independent vs assisted score, counts) - `genel-bakis`
- Öğrenme Kanıtları (evidence cards; badge shows items waiting for review) - `kanitlar`
- Demo Ayarları (demo reset) - `demo`

- Each page has exactly one h1 (heading order fixed: h1 > h2 > h3). Unknown hashes fall back to the portal's first tab.
- "Öğretmen/Öğrenci portalına geç (demo)" link at the bottom of each sidebar replaces the top switch; a real login/role split is out of MVP scope and would need a contract.
- Mobile (< 768 px): the sidebar becomes a top block with wrapping nav links.

### Verification
- `npx tsc -b`, `npm run lint`, `npm run build`: pass
- `npm test`: 24 passed
- `npm run test:e2e`: 38 passed (rewritten specs: portals, student, teacher, quality). Every page of both portals at 360/768/1024/1440 px: one h1, no overflow, axe 0 violations, no console errors; keyboard-only task; reduced motion; 44 px targets; no auto-scroll; tab-switch keeps the chat
- Screenshot review at 1200 and 360 px
