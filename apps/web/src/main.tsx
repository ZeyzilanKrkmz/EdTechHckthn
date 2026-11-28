import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MotionConfig } from "motion/react";
import App from "./App";
import { ToastProvider } from "./ui";
import "./styles/fonts.css";
import "./styles/base.css";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false } },
});

async function enableMocking() {
  // Opt-in only: a build without VITE_USE_MOCK="true" always talks to the real API.
  if (import.meta.env.VITE_USE_MOCK !== "true" && !import.meta.env.DEV) return;
  if (import.meta.env.VITE_USE_MOCK === "false") return;
  try {
    const { worker } = await import("./mocks/browser");
    await worker.start({ quiet: true });
  } catch (error) {
    // A failed mock worker must never block the app from rendering, but it must not be silent.
    console.error("MSW mock worker failed to start", error);
  }
}

enableMocking().then(() => {
  createRoot(document.getElementById("root")!).render(
    <StrictMode>
      <QueryClientProvider client={queryClient}>
        <MotionConfig reducedMotion="user">
          <ToastProvider>
            <App />
          </ToastProvider>
        </MotionConfig>
      </QueryClientProvider>
    </StrictMode>,
  );
});
