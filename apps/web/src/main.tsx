import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MotionConfig } from "motion/react";
import App from "./App";
import "./styles/base.css";
import "./styles/sketch.css";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false } },
});

async function enableMocking() {
  // Mock is the default until the real API is wired; VITE_USE_MOCK=false disables it.
  if (import.meta.env.VITE_USE_MOCK === "false") return;
  try {
    const { worker } = await import("./mocks/browser");
    await worker.start({ quiet: true });
  } catch {
    // A failed mock worker must never block the app from rendering.
  }
}

enableMocking().then(() => {
  createRoot(document.getElementById("root")!).render(
    <StrictMode>
      <QueryClientProvider client={queryClient}>
        <MotionConfig reducedMotion="user">
          <App />
        </MotionConfig>
      </QueryClientProvider>
    </StrictMode>,
  );
});
