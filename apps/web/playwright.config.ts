import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  // live.spec.ts needs a real backend: run it with `npm run test:e2e:live`.
  testIgnore: "live.spec.ts",
  use: {
    baseURL: "http://localhost:4173",
    // Kiko's first-visit bubble is already dismissed in every test except its own spec (which clears this).
    storageState: {
      cookies: [],
      origins: [
        {
          origin: "http://localhost:4173",
          localStorage: [{ name: "kiko:welcome:v1:stu_ece_8a", value: "seen" }],
        },
      ],
    },
  },
  webServer: {
    command: "npm run build && npm run preview -- --port 4173",
    url: "http://localhost:4173",
    // Mock API is opt-in: production builds never fall back to fake data.
    env: { VITE_USE_MOCK: "true" },
    reuseExistingServer: true,
    timeout: 120000,
  },
});
