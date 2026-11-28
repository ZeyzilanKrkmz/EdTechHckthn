import { useSyncExternalStore } from "react";

function subscribe(callback: () => void): () => void {
  window.addEventListener("hashchange", callback);
  return () => window.removeEventListener("hashchange", callback);
}

const getSnapshot = (): string => window.location.hash.replace(/^#/, "");

/** Current hash path, e.g. "/ogrenci/gorevlerim". Deep-linkable, no router dependency. */
export function useHashRoute(): string {
  return useSyncExternalStore(subscribe, getSnapshot, () => "");
}

export type PortalKey = "student" | "teacher";

export function portalOf(path: string): PortalKey {
  return path.startsWith("/ogretmen") ? "teacher" : "student";
}
