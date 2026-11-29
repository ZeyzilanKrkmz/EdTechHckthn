// "Yeni analiz" marker (ZILAN-GAM-09): set after a confirm that saved results, cleared when the
// class summary is opened. Kept in the browser only.
import { useSyncExternalStore } from "react";

const KEY = "kiko.oyss.new-analysis";
const listeners = new Set<() => void>();

function read(): boolean {
  try {
    return localStorage.getItem(KEY) === "1";
  } catch {
    return false; // storage blocked: the marker is optional
  }
}

export function setNewAnalysis(value: boolean): void {
  try {
    if (value) localStorage.setItem(KEY, "1");
    else localStorage.removeItem(KEY);
  } catch {
    return;
  }
  for (const listener of listeners) listener();
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export const hasNewAnalysis = read;
export const useNewAnalysis = (): boolean => useSyncExternalStore(subscribe, read);
