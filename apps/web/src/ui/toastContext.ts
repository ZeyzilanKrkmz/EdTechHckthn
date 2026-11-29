import { createContext, useContext } from "react";

export type ToastKind = "success" | "error" | "info";

export interface ToastApi {
  show: (kind: ToastKind, message: string) => void;
}

export const ToastContext = createContext<ToastApi>({ show: () => undefined });

/** Works without a provider (tests, isolated stories): then it does nothing. */
export function useToast(): ToastApi {
  return useContext(ToastContext);
}
