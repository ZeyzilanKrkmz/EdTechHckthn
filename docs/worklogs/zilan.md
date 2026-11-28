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
