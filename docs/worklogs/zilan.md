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
