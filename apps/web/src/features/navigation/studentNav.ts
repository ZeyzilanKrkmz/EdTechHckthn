import type { NavItem } from "../../components/layout/Sidebar";
import { ROUTES } from "./studentRoutes";

/** Sidebar tabs for the student portal (wording is student-facing). */
export const STUDENT_NAV: readonly NavItem[] = [
  { path: ROUTES.home, label: "Ana Sayfa", icon: "home" },
  { path: ROUTES.universe, label: "Evren", icon: "planet" },
  { path: ROUTES.mission, label: "Görevlerim", icon: "tasks" },
  { path: ROUTES.collection, label: "Koleksiyonum", icon: "trophy" },
  { path: ROUTES.recommended, label: "Sana Önerilenler", icon: "star" },
];
