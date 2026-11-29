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

## Contract migration + demo content label (after ZILAN-GAM-06)

- Copied `packages/contracts/generated/contracts.ts` (origin/dev) to `apps/web/src/types/generated.ts`; `src/api/types.ts` now only re-exports it. Hand-written types removed.
- Adapted to real shapes: chat `reply.text` / `kiko_mood` / server-assigned `session_id`, evaluate request without `scenario_id`, `matched_signals` objects, dashboard `topic_mastery` per student (+ `?student_id=`), `teacher_flag` values, `in_progress` status, Partial `topic_mastery` (via `masteryOf`). MSW now returns contract-shaped bodies and `ErrorResponse` errors.
- Zones now read kati/gaz from the twin (earlier CROSS_TEAM_REQUEST for kati_basinci/gaz_basinci is resolved).
- Content links: placeholder/non-https URLs are shown as "Demo içeriği - doğrulanmadı" and not offered as a live link (student and teacher). Heuristic only, the contract has no verified flag.
- CROSS_TEAM_REQUEST (Gizem/Zeynep): real resources (video / simulation / experiment) with URL, duration_min, format are needed for the seed; UI switches to live links automatically once the URL is https and not a placeholder host. Optional: a `link_verified` field on ContentTwin.
- Verification: tsc, lint, vitest 71, playwright 51 passed.

## Kiko Keşif Atlası refactor (product owner request, frontend only)

The pasted brief named files that do not exist in this repo (`styles.css`, `StudentExperience.tsx`, `PlanetArtwork.tsx` ...). The product owner chose "adapt and apply all", so every item was mapped onto the current structure; nothing was rewritten from scratch.

### Done
- Tokens: one OKLCH semantic set in `apps/web/src/styles/tokens.css` (student and teacher share it; the old `data-theme` overrides are gone). Legacy names are aliases of the semantic tokens, no parallel palettes. Palette from the product owner (#FFF2E8 / #FFFBF7 / #F26F63 / #5FB3C2 / #6EB58E / #E9B949 / #A58AD0 / #263547) written as OKLCH; dark "-ink" variants and `--color-on-accent` keep text at 4.5:1. No raw hex outside the token file (a unit test scans css and tsx)
- Mission FSM: `features/mission/fsm.ts` (`MissionStage`, `toMissionStage`, `deriveMission`) maps the backend `state` and is the only source for stepper, scene emphasis and the evaluate action. Kiko mood: `features/kiko/mood.ts` (evidence > busy > error > twin > curious)
- Scenario: A Kuyusu (50 m, narrow) vs B Gölü (10 m, wide) in the title, brief, Kiko's opening, mock replies, labels. Scenario id `derin_deniz_baraj_01` is unchanged (contract)
- Sentence starters only fill the textarea and focus it; the note under the box says so. Evaluation is now an explicit student action (no auto-evaluate)
- Split stage: `DeepSeaPressureScene` (SVG, relative model P ~ density x depth, labelled as relative) + chat; the scene stacks first on phones
- `GalaxyMap` (SVG route, 7 nodes, mouse/focus/Enter/Space, info panel, only the map scrolls on phones) above the planet cards; `PlanetArtwork` draws 7 original planets as code-based SVG
- `TactileButton` (3 variants, spring, 44 px, no motion when disabled or reduced motion)
- Component split under `components/student/`: `StudentExperience` (orchestration, recommendations loaded here), `StudentSidebar`, `PageHeading`, `pages/{Home,Universe,Mission,Collection,Recommendations,Planet,GuidedPath}Page`, `GalaxyMap`, `DeepSeaPressureScene`, `planetCatalog.ts`, `studentConstants.ts`, `studentTypes.ts`. `layout/Sidebar` is shared with the teacher portal

### Not done / differences from the brief
- `.claude/ui-profile.md` and the named source files do not exist here
- No `refreshKey` remount existed; the success card stays visible (tested)
- No dependency added; no backend, contract or generated file touched

### Verification
- `npx tsc -b`, `npm run lint`: clean
- `npm test`: 137 passed; `npm run build`: ok
- `npm run test:e2e` (Playwright + axe): 84 passed; every page of both portals at 320/375/768/1024/1440 px: no horizontal overflow, axe clean, no console errors; keyboard-only task, reduced motion, 44 px targets, FSM-driven scene, starters, galaxy map keyboard use
- Screenshots (`artifacts/ui/`): universe-1440, universe-375, mission-1440, mission-375 (+ home-1440, teacher-1440); fonts ready, no loading state, no horizontal scroll at 375
- Not done: no manual screen-reader pass, no real backend run (MSW mock only)

## Learning-stage redesign (2026-11-28)

Student UI moved from a card dashboard to a learning-stage layout (context, observation, thinking, experiment, evidence, reward).

### Done
- Palette "Mercan Gunlugu" in OKLCH tokens; flat UI (no gradients, no dashed borders, radii 6-14px, no static shadows); Nunito only
- New `src/ui/stage/`: LearningCanvas, EditorialFrame, AnnotationRail, ExperimentStage, EvidenceRail, CollectionShelf/SpecimenSlot/Catalog/AtlasEmpty; Stepper doubles as ProgressSpine
- Home: one active-mission frame, one primary CTA, single evidence line (independent/assisted/Kiko energy), Baros spine, upcoming timeline, Kiko note as annotation rail
- Mission: brief, spine, scene + GuidanceRail (replaces KikoChat), EvidenceComposer, sober completion
- Collection: shelf with earned/active/locked slots, catalog, empty atlas page; Universe: map plus open info strip, no planet card grid
- Guard tests in `tokens.test.ts` (no gradients, no dashed, radius scale, no heavy shadows, no bubble fonts)

### Verification
- tsc, lint clean; 169 unit tests; build ok; 84 e2e (axe, 320/375/768/1024/1440 overflow) passed
- Screenshots in `artifacts/ui/after/` (home, mission, collection, universe at 1440 and 375), reviewed by eye

### Not done
- No 768/320 screenshots reviewed by eye; no manual screen-reader pass
- Nothing committed; CHANGELOG.md not found in repo root

## Product UI/UX completion pass (2026-11-28)

Status: done locally on `feat/zilan-gamification`; not committed or pushed.

### Implemented
- Removed the remaining hand-drawn/wireframe layer, corner ticks, Virgil asset, hard offset button treatment and the unused legacy `StudentPortal` screen set.
- Kept one shared OKLCH token system for student and teacher views; strengthened muted, danger and button text contrast to WCAG AA.
- Added/reused `MetricStrip`, `EmptyState`, `LoadingSkeleton`, `ConfirmDialog`, `PageTransition` and learning-stage components. Motion is 150-260 ms, layout-safe and reduced-motion aware.
- Student: active mission is the home focus; Kiko is an annotation rail; progress and Baros use rails/spines; universe keeps one controlled dark map; mission is scene-first with guidance second; collection uses shelf/slots; recommendations use three equal desktop items and compact metadata.
- Teacher: compact metric strip and one insight area; independent/assisted comparison; profile definition grid and grouped form; explanatory evidence empty state; content recommendations are compact responsive accordion rows; demo reset has an explicit impact statement, focus-trapped confirmation and `aria-live` result.
- Responsive navigation is a keyboard-usable compact horizontal rail on narrow screens. Turkish text wraps without page-level horizontal overflow.

### Verification (all green)
- `npm run build`: pass (Vite reports only the existing >500 kB bundle advisory)
- `npm run lint`: pass
- `npm test`: 23 files, 170 tests passed
- `npm run test:e2e`: 87 tests passed
  - every student and teacher route at 320, 390, 768, 1024, 1280 and 1440 px
  - no page-level horizontal overflow, axe violations or browser console/page errors
  - keyboard-only mission flow, visible focus, approximately 44 px touch targets, reduced motion
  - demo confirmation/reset, retry/busy/error states, student-to-teacher evidence flow

### Visual artifacts
- 18 reviewed PNGs under `artifacts/ui/final/`
- 1440: student home, universe, mission, collection, recommendations; teacher overview, profiles, evidence, content, demo and reset confirmation
- 390: student home, universe, mission, collection; teacher overview, content and demo

### Follow-up
- Real backend and a manual screen-reader pass were not available; browser verification used the contract-shaped MSW environment.
- Production bundle is about 516 kB before gzip; code splitting can be handled separately without changing this UI pass.

## Kum Atlası UI dönüşümü (2026-11-28)
- Kapsam: tek OKLCH token seti (canvas/shell/surface/raised, teal primary, coral sınırlı accent), 1px yumuşak border, offset gölge kaldırma, kaydırmalı ana sayfa yüzeyi, sidebar aktif durumu (soft fill + 3px çizgi, Motion layoutId), Button varyantları (primary/secondary/ghost/destructive + loading).
- Varsayım: palet renkleri dolgu rengidir; metin için AA uyumlu "-ink" varyantları ve `--color-control-border` (3:1) eklendi. muted/subtle metin rengi AA için palet değerinden koyulaştırıldı.
- Test: tsc, oxlint, vitest 173/173, playwright 87/87 (axe 390-1440), build başarılı.
- Ekranlar: artifacts/ui/sand/ (1440, 390, 320; `-before` dosyaları önceki hâl).

## Portal polish: sidebar, profile, dashboard cards, planets, seals (2026-11-29)
- Yeni bağımlılık yok: Sheet, ProfileMenu, Toast, SectionCard, SealMedal kendi CSS + Motion + focus-trap hook ile yazıldı.
- Gradient yalnızca gezegen (PlanetArtwork) ve mühür (SealMedal) dosyalarında serbest (ürün kararı); test buna göre güncellendi.
- Mobil: sidebar drawer (Sheet), Evren dikey rota. Profil menüleri demo sürümünde sayfa yok: seçim açık bir bildirim gösterir.
- Test: tsc, oxlint, vitest 173/173, playwright 87/87, build başarılı.

## Micro-interaction katmanı, dijital ikiz Kiko (2026-11-29)
- `styles/interactions.css`: fx-card / fx-soft / fx-border / fx-selected / fx-edge / fx-icon / fx-cta ortak varyantları; gradient ve border tokenları `tokens.css` içinde.
- KikoTwin (Evren haritası), KikoWelcome (ilk giriş balonu, `kiko:welcome:v1:<studentId>` localStorage anahtarı), profil menüsünde "Kiko'yu tanı".
- Test: tsc, oxlint, vitest 173/173, playwright 93/93, build başarılı.

## Kontrat v2.0.0 geçişi (2026-11-29)
- `src/types/generated.ts` origin/dev v2.0.0 ile değiştirildi (kaynak: packages/contracts/generated/contracts.ts).
- v2'de kalkanlar: `ContentTwin.duration_min`, `StudentTwin.learning_profile`, sinyaller `format_preference` / `attention_span_fit` / `duration_penalty`. Yeni sinyal: `active_format`.
- Öğrenci önerileri artık dikkat süresine göre değil, yalnızca https + skor sırasına göre süzülüyor (`studentRecommendations(recs)`); öğretmen kontrolünden "süre" kaldırıldı.
- Öğretmen profil formu (öğrenme tercihleri girişi) kaldırıldı; "Öğrenci Profilleri" sayfası ölçülen veriyi gösteren salt okunur kart oldu (kontratta kaydedilecek profil alanı yok).
- Mock veri kilitli fixture'larla hizalandı (skorlar, sinyaller).
- Test: tsc, oxlint, vitest 158/158, playwright 94/94, build başarılı. Gerçek backend ile uçtan uca denenmedi.

## E2E gerçek backend'e karşı (2026-11-29)
- `playwright.live.config.ts` + `e2e/live.spec.ts` + `npm run test:e2e:live`. Mock suite (`npm run test:e2e`) `live.spec.ts` dosyasını çalıştırmaz.
- Ön koşul: API ayakta olmalı ve `CORS_ORIGINS` içinde `http://localhost:4175` bulunmalı (adres `E2E_API_URL`, varsayılan 127.0.0.1:8765). Her test başında `POST /api/demo/reset` çağrılır: yalnızca demo backend'e karşı çalıştırın.
- Gerçek durum makinesi 3 turda bitmiyor; helper evaluate düğmesi çıkana kadar cevap verir. Sonuç: 5/5 geçti (MOCK_MODE=true, in-memory depolama).
- Bilinen sınır: gerçek Ollama modeliyle denenmedi.

## Kiko presence mekanizması (2026-11-29)
- features/kiko/presence.ts (saf reducer), usePresence.ts (sohbet olaylarına bağlar), KikoPresence.tsx (canlı dinleyici + SpokenText daktilo).
- İstemci yalnızca etkileşim sinyallerine (odak, yazma, duraklama, gönderme, cevap) tepki verir; içerik yargısı backend kiko_mood/state ile gelir.
- Semra metinleri (P4/H1/H3/H5/H7/P5) uygulandı; test: vitest 170, playwright 96.

## Simülasyon sekmesi: karar ve ilk dilim (2026-11-29)
- Ürün kararları: apps/web/design/simulation-spec.md. Senaryo yapılandırması, onaylı ifadeler, ses kanalı soyutlaması ve Kiko-odaklı düzen uygulandı.
- CROSS_TEAM_REQUEST: Zeynep (senaryo listesi, onaylı konu bayrağı, değişken adım), Semra (gezegen başına problem/akış), Gizem (senaryo+onay saklama), ses sağlayıcısı kararı.
- Test: vitest 170, playwright 96, tsc ve oxlint temiz.

## Dijital ikiz sesi, Evren oyunlaştırması, profil sayfaları (2026-11-29)
- `features/kiko/twinVoice.ts`: Kiko öğrencinin dijital ikizi olarak birinci ağızdan konuşur ("... öğrendim", "... kafama yatmıyor"). Yalnızca ölçülen veriden: öğrendim = `mastered`, kafama yatmıyor = aktif yanılgı, başlamadım = `foggy`, yardımla/tek başıma farkı >= 20. Veri yoksa cümle de yok.
- Evren: `ExplorerHud` (seviye, sonraki unvana kalan bağımsız puan, enerji/anahtar/gezegen/görev sayaçları, CountUp), `QuestList` (3 görev + ödül), `TwinStory` ("Kiko'nun ağzından"). Kiko'ya tıklanınca balon artık ikizin kendi cümlesini söyler. Hepsi `features/universe/progress.ts` içinde türetilir, saklanan sayaç yok.
- Seviye tablosu `level.ts` içinde tek yerde (`nextLevel` eklendi).
- Profil: `/ogrenci/profil` (seviye, mühür, anahtarlar, konu durumları, ikiz hikâyesi) ve `/ogretmen/profil` (demo kimlik, öğrenci sayısı, bekleyen kanıt). Profil menüsündeki "Profilim" artık gerçekten gider; Ayarlar/Yardım/Bildirim hâlâ "demo sürümünde yok" der.
- Varsayım: oyun öğeleri (seviye eşikleri, görev metinleri) ürün sahibi onayı bekliyor. Backend'e yeni alan gerekmedi.
- Test: tsc, oxlint, vitest 188/188, playwright 99/99 (axe + taşma, profil sayfaları dahil), build başarılı. Ekran görüntüleri: artifacts/ui/twin/.

## Demo bulguları (Zeynep E1.6) ve Semra K-022/K-023/K-026 metinleri (2026-11-29)

Dal: `fix/zilan-demo-findings` (`origin/dev` üzerinden).

- Senaryo tek hikâye: sahne, görev kartı, ana ekran, rozet, öğretmen etiketi ve mock cümlesi "iki tank, ikisinde de su 5 m" (K-022). Başlıklar Semra'nın onaylı metinleri.
- Sahne: geniş tank solda, dar tank sağda; derinlik cetveli ilk gösterim, oklar `density_transfer`'da, sayılar `ready_to_evaluate`'te (K-023). Yoğunluk aşamasında biri tatlı, biri tuzlu su aynı anda görünür; su türü düğmesi kalktı (sabit eşleme).
- Formül alt yazısı kalktı (K-026 a); tek nötr başlatıcı "Bence ... çünkü ...".
- Değerlendirme başarılı olunca `["recommend", studentId]` sorgusu yenileniyor ("Sana Önerilenler" eski kalmıyor).
- Kapanış kartında alıntı zaten noktayla bitiyorsa ikinci nokta eklenmiyor.
- `e2e/live.spec.ts` cümleleri `tests/ai/test_api_wiring.py` `DEMO` cümleleriyle hizalandı (yedekler duruyor). Canlı (Docker) koşu bu oturumda ÇALIŞTIRILMADI.
- Doğrulama (yerel): tsc, oxlint temiz, vitest 189/189, Playwright (MSW) 99/99 (`--workers=3`), sahne ekran görüntüsü elle kontrol edildi.
- K-027 a: twin `mastered` ise görev tamamlandı sayılır; görev sayfası yeni oturum/sohbet açmaz, kapanış kartı ve "Tamamlandı" etiketi görünür, ana ekranda da etiket. Test: `e2e/student.spec.ts` (mastered twin, sohbet isteği yok).
- L-2: `splitReasoning` (`features/teacher/evidence.ts`) `ai_reasoning` metnini "Sonraki adım:" işaretinden böler; kartta ayrı "Sonraki adım" kutusu (yeniden yazım yok, işaret yoksa kutu yok). Birim ve e2e testli.
- S2-06: öğrencinin ilk cevabına kadar sahne yalnız sis ve "Önce senin tahminin: dipteki basınçlar sence nasıl?" sorusu; tank, denizaltı, etiket ve ölçü ilk mesajdan sonra görünür (`fogged` prop, `data-fogged`). Birim ve e2e testli; ekran görüntüsü elle bakıldı, görsel olarak sade.
- Açık: K-026 b "Cümle başlatıcı iste" yardımı (Gizem `performance_type` bağımlılığı).

## K-026 b: "Cümle başlatıcı iste" yardımı (2026-11-29, başladım)

Dal: `feat/zilan-starter-help` (PR #18 dalının üstünde).

- Serbest başlatıcı "Bence ... çünkü ..." aynen kaldı. İçerikli başlatıcılar (`HELP_STARTERS`) ayrı, açılır bir "Cümle başlatıcı iste" yardımında; yanında "Bu yardımı kullanırsan görev destekli sayılır."
- Yardım başlatıcısı kutuya konup gönderilen metin hâlâ onu taşıyorsa istek `performance_type: "assisted"` gönderir; sonraki tüm mesajlar da `assisted` gider (backend tek yönlü düşürme yapınca oturum türü uyuşsun diye). Kendi cümlesine çevrilen ya da serbest başlatıcıyla yazılan metin `independent` kalır.
- **Varsayılan KAPALI** (`VITE_STARTER_HELP=true` ile açılır). Neden: dev'de `services/api/app/orchestration/services.py` `_chat`, oturum `independent` iken `performance_type=assisted` isteğini hâlâ 409 ile reddediyor. Zeynep'in K-026 b düşürme işi dev'e girince bayrak açılacak.
- Mock `/api/simulation/chat` da `assisted` isteğini oturum boyunca korur.
- Test: `KikoGuidance.test.tsx` (kapalı varsayılan, etiket ve not, gönderim ve sonraki mesajlar `assisted`, serbest başlatıcı ve yeniden yazılmış metin `independent`). Yerel: tsc, oxlint temiz, vitest 199/199, Playwright 101/101. Backend ile uçtan uca denenmedi.
- Açık: bayrağın açılması (Zeynep düşürme PR'ı), Gizem'in `performance_type` yazımı, Semra'nın uçtan uca kabul testi.

**CROSS_TEAM_REQUEST → Zeynep (K-026 b, backend) · bayrağı açmanın koşulu**
- Bugün `services/api/app/orchestration/services.py` `_chat`: `performance_type` istekte verilmişse ve oturum türünden farklıysa 409 (`performance_type bu görevin türüyle uyuşmuyor.`). Oturum `independent` iken `assisted` mesaj gelince bu da 409 oluyor.
- İstenen (Semra K-026 b ile aynı): oturum `independent` iken gelen `performance_type=assisted` mesajı 409 yerine oturumu tek yönlü `assisted`'e düşürsün; `assisted` oturumu `independent`'a yükseltme yine 409. Yanıtın `performance_type` alanı `assisted` dönsün. Kontrat alanı değişmez.
- Frontend sözleşmesi (PR #21): yardım başlatıcısı kullanılınca ilk `assisted` mesajdan sonra oturumun TÜM mesajları `assisted` gönderilir. Bu yüzden düşürme sonrası `assisted` istek `assisted` oturumda kabul edilmeli (bugün de kabul ediliyor).
- Kabul: (1) `independent` oturum + `assisted` mesaj: 200, yanıt `assisted`; (2) sonraki `assisted` mesajlar: 200; (3) `assisted` oturum + `independent` mesaj: 409; (4) düşürme sonrası kanıt `assisted`, bağımsız skor 35'te kalır.
- Zilan: bu iş dev'e girince `VITE_STARTER_HELP=true` açılır (derleme ortamı: `infra/web/Dockerfile` build arg ya da `.env`), tarayıcıda yardım akışı denenir ve `test:e2e:live`'a bir senaryo eklenir. Zeynep: dev'e girince bu worklog'a SHA yaz.

**CROSS_TEAM_REQUEST → Gizem (K-026 b)**
- Oturum depoları (bellek ve Postgres) düşürülmüş oturumun `performance_type`'ını `assisted` olarak yazsın ve kanıta bu değer taşınsın (Zeynep'in Y12 notu: "oturum depoları `performance_type`'ı yazmalı"). Kabul: düşürme sonrası yeniden yüklenen oturum `assisted`, öğretmen kartı "Destekli (ipucuyla)".

**CROSS_TEAM_REQUEST → Semra (K-026 b)**
- Uçtan uca kabul testi: yardım başlatıcılı mesajla gelen oturumun kanıtı `assisted`, bağımsız skor değişmez, yanılgı etiketi durur. `tests/ai` tarafında değişiklik gerekip gerekmediğinin kontrolü (Kiko'nun cümle kurallarına etkisi yok, başlatıcı yalnız öğrenci metnine girer).

### PR #18 inceleme düzeltmeleri (Semra, 2026-11-29)
- Çubuk etiketleri su türünü yazıyor ("Dar tank · tuzlu su", "Geniş tank · tatlı su"): dar tankın 5,2'si şekil etkisi gibi okunmasın.
- Basınç okları her aşamada eşit uzunlukta; fark yalnız `ready_to_evaluate` sayılarında.
- Mock Kiko cümlesi büyük harfle başlıyor.
- PR açıklamasındaki "formula caption removed" düzeltildi: alt yazı kaldırılmadı, "Göreli model: sayılar mutlak değil, yalnız karşılaştırma içindir." olarak yeniden yazıldı.

### S2-06 sis düzeltmesi (Semra ikinci inceleme, 2026-11-29)
- Hata: sis `stage === "misconception_present"` şartına bağlıydı; gerçek backend açılış turunda `depth_probe`'a geçtiği için Docker'da sis, Kiko'nun ilk mesajı gelince kalkıyordu. Mock açılışı `misconception_present` döndürdüğü için MSW testleri bunu göstermedi.
- Düzeltme: `fogged` yalnız "öğrenci mesajı yok" (ve görev tamamlanmamış) şartına bağlı; mock açılış yanıtı gerçek backend gibi `depth_probe`. e2e testleri açılıştan sonra `depth_probe` + sis durumunu doğruluyor.
- Ders: mock durumları backend `state_machine` ile karşılaştırılmadan "tamam" denmemeli; `test:e2e:live` hâlâ Docker'a karşı koşulmadı.

### Teslim sonrası notu: "konu tamamlandı" ile "bu görev tamamlandı" (Semra, PR #18 ikinci inceleme)
- Bugün K-027 a, twin `mastered` ise görevi tamamlandı sayıyor (`StudentExperience.tsx` `taskDone`). Tek görevli demoda doğru.
- Aynı konuda birden çok görev olunca (Derin Deniz ve Dalgıç ikisi de sıvı basıncı) konu durumu görev durumunu temsil etmez: konu `mastered` olunca ikinci görev de "Tamamlandı" görünür. Ayrım gerekir.
- Gereken: görev bazında tamamlanma bilgisi. Frontend kanıt listesinden çıkaramaz (öğrenci twin'inde kanıt listesi yok); öğrenciye açık, senaryo bazlı bir alan ya da uç lazım (CROSS_TEAM_REQUEST → Zeynep: `scenario_id` bazında tamamlanma, K-027 b'nin kontrol ettiği "bu senaryoda daha önce kanıt var" bilgisinin öğrenci tarafına açılması).
- Zilan: bu alan gelince `taskDone` senaryo bazlı okunur; o zamana kadar `mastered` yaklaşımı kalır.

### Kapanış kartı sonucu kanıttan okur (Semra AI-08 entegrasyon notu, 2026-11-29)
Dal: `fix/zilan-closing-resolved` (PR #18 dalının üstünde).

- `ready_to_evaluate` her zaman "çözüldü" demek değil. `evaluate` yanıtındaki `evidence.misconception_resolved` hook'ta `resolved` olarak tutulur (sessionStorage'a da yazılır; eski oturumlarda `null` = bilinmiyor, eski metin).
- `resolved === false` ise kapanış kartı: "Kanıtın öğretmenine gitti", "Kiko henüz tam ikna olmadı. Öğretmenin kanıtını inceleyecek; ..." ; kapı, altın mühür, rozet, keşif kartı ve Kiko kutlaması yok; skor "yükseldi" okuması yalnız gerçekten arttıysa.
- Bu durum için metin Semra tarafından onaylanmadı (yeni cümle): inceleyip gerekirse değiştirsin.
- Test: `MissionClosing.test.tsx` (çözüldü, çözülmedi, bilinmiyor). `vision.spec.ts` adım çubuğu testi açılış durumuna göre düzeltildi (yarış koşuluydu; mock açılışı artık `depth_probe`).
- Yerel: tsc, oxlint temiz, vitest 197/197, Playwright (MSW) 101/101 son tam koşuda 1 yarış hatası verdi, düzeltilip `vision.spec.ts` 10/10 geçti; tam takım düzeltmeden sonra yeniden koşulmadı. Gerçek backend ile denenmedi.

## Semra uçtan uca bulguları, ortak bileşen birliği (2026-11-29)

**Durum:** kod hazır, commit'lenmedi (`feat/zilan-e2e-fixes`, `dev` e1fe353 üzerinden).
- Kapanış kartı artık `evidence.student_quote`'u gösterir (oturumla birlikte saklanır; eski oturumda son öğrenci mesajı yedek).
- Yoğunluk sayıları (1,00 / 1,03) `showNumbers` (ready_to_evaluate) adımına ertelendi; yoğunluk adımında yalnız su adı görünür.
- K-016 / Y6.1: üst unvan "Baros Ustası" yerine "Baros Kaşifi". Sonraki gezegenin yolu (`derivePlanets` üçüncü parametre `approvedTopics`) öğretmen onayına bağlı; kontratta onay alanı olmadığı için şimdilik hiçbir konu onaylı sayılmaz, Kimara "Yolu açıldı" demez. Gezegen sayfası aynı kurala uyar. Ürün sahibi onayı gerekir (isim ve kural benim önerim).
- `VITE_STARTER_HELP` varsayılan açık (`!== "false"`); kapatmak için `false`. TEACHER_AI bayrağı önceki PR'da kalktı.
- Ortak bileşenler: `RowList`/`RowItem`, `FileField`, `Disclosure`, `TagList`, `EmptyState.headingLevel`. Sınıf Analizi, Genel Bakış sınıf listesi, Sınav Sonuçları ve Sınav Kazanımları bunları kullanır; `ExcelUpload`, `ExamUploadPage.css`, `.roster`, `.class-ai__*` satır CSS'leri silindi.
- Kalite taraması Sınav Sonuçları ve Sınıf Kazanımları rotalarını da kapsar (bilinen, bilerek 404 dönen boş durum konsol satırı süzülür).
- Doğrulama: tsc ve oxlint temiz, vitest 231/231, Playwright mock 102/102. Canlı e2e bu değişikliklerden sonra çalıştırılmadı.

## Öğretmen portalı: platform bileşenlerine uyum (2026-11-29)

**Durum:** kod hazır (`feat/zilan-file-button`).
- Dosya seçici artık platform `Button`'u (yerel kutu gizli, input etiketli ve erişilebilir).
- Yeni ortak bileşenler: `SearchField`, `Toolbar`, `FactList`, `ProfileSummary`; `SectionCard` `danger` tonu ve `eyebrow`; `Disclosure` zengin özet, `RowItem` `data-*`.
- Taşınan sayfalar: İçerik Önerileri (ham `input/select` ve özel akordeon gitti), Genel Bakış içgörü kartı, Öğrenci Profilleri, Profilim, Kanıtlar bölümü ve kanıt gerçekleri, Demo Ayarları tehlikeli işlem kartı.
- `TeacherPages.css` 664 satırdan 78'e indi (kullanılmayan sayfaya özel kurallar silindi); `EvidenceCard.css` ölü kuralları temizlendi.
- Kapsam dışı (denetlendi, dokunulmadı): öğrenci portalındaki ham `button/textarea/input` (EvidenceComposer, GuidedPathPage, KikoWelcome, GuidanceRail, MissionPage, GalaxyMap): defter temalı öğrenci arayüzü ayrı karar gerektirir.

## Öğrenci portalı: platform bileşenleri, ortak başlık, portal ayrımı (2026-11-29)

**Durum:** kod hazır (`feat/zilan-student-ui`, `feat/zilan-file-button` üzerine).
- Yeni ortak bileşenler: `IconButton` (`.icon-btn` artık tek yerde), `TextAreaField`, `RadioGroup`.
- Taşınanlar: cümle başlatıcı çipleri ve yardım düğmesi (`Button`, `TagList`), cevap kutusu (`TextAreaField`), mikrofon, dinle, menü ve Kiko karşılama kapatma düğmeleri (`IconButton`), karşılama ve görsel büyütme düğmeleri (`Button`), rehberli yol fikir kutusu ve mini soru (`TextAreaField`, `RadioGroup`), Profilim ve "Kiko'nun ağzından" (`SectionCard`, `ProfileSummary`, `FactList`, `RowList`). Ölü CSS temizlendi.
- Görevlerim başlığı tüm sorular için ortak: "Ejderhanı nasıl eğitirsin?" (Ana Sayfa kartı ve senaryo verisi değişmedi).
- Portal ayrımı: öğrenci kapanış kartındaki "Öğretmen görünümünü aç" ve öğretmen Kanıtlar boş durumundaki "Demo görevini görüntüle" kaldırıldı. Tek geçiş kenar çubuğundaki "portalına geç (demo)" bağlantısı (karar: kalsın). e2e `portals stay apart` içerik alanında çapraz bağlantı olmadığını denetler.
- Bilerek dokunulmayan öğrenci kontrolleri: GalaxyMap gezegen düğümleri (harita etkileşimi), oyun listeleri (hazine, anahtar, görev; özel görsel tasarım).

**Logo (2026-11-29):** `assests/logo/kikoLogo.jpeg` kaynak olarak repoya eklendi. Beyaz zemini şeffaflığa çevrilmiş sürümü `apps/web/public/brand/kiko-logo.png` (257x104); "k" simgesi `kiko-icon-32/256.png` ve `kiko-apple-touch.png` (favicon). Kenar çubuğunda (iki portal) ve mobil üst çubukta metin "Kiko" ve gezegen simgesi yerine logo kullanılır; eski `.sidebar__mark`/`.sidebar__logo` CSS'i silindi. `favicon.svg` dosyası duruyor ama artık bağlı değil.
