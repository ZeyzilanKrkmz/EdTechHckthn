import { defineConfig } from "@playwright/test";

/**
 * E2E against the REAL backend (contract v2). The mock suite stays in playwright.config.ts.
 *
 * Prerequisite: the API is already running and allows this origin, for example
 *   cd services/api
 *   CORS_ORIGINS=http://localhost:4175 MOCK_MODE=true DEMO_FALLBACK=true \
 *     .venv/Scripts/python -m uvicorn app.main:app --port 8765
 * Override the API address with E2E_API_URL. The suite resets the demo student before each test,
 * so run it only against a throwaway/demo backend, never a production one.
 */
const API_URL = process.env.E2E_API_URL ?? "http://127.0.0.1:8765";
const PORT = 4175;
const ORIGIN = `http://localhost:${PORT}`;

export default defineConfig({
  testDir: "./e2e",
  testMatch: "live.spec.ts",
  // One shared demo student: tests must not run in parallel.
  workers: 1,
  fullyParallel: false,
  use: {
    baseURL: ORIGIN,
    storageState: {
      cookies: [],
      origins: [
        {
          origin: ORIGIN,
          localStorage: [{ name: "kiko:welcome:v1:stu_ece_8a", value: "seen" }],
        },
      ],
    },
  },
  webServer: {
    command: `npm run build && npm run preview -- --port ${PORT} --strictPort --bypass-lock`,
    url: ORIGIN,
    env: { VITE_USE_MOCK: "false", VITE_API_BASE_URL: API_URL },
    // A reused server could be a mock build: always start our own.
    reuseExistingServer: false,
    timeout: 120000,
  },
});
