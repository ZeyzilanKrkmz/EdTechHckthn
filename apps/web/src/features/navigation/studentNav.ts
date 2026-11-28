import type { NavItem } from "../../components/layout/AppShell";

/** Sidebar tabs for the student portal (wording is student-facing). */
export const STUDENT_NAV: readonly NavItem[] = [
  { path: "/ogrenci/ana-sayfa", label: "Ana Sayfa", icon: "home" },
  { path: "/ogrenci/gezegenim", label: "Gezegenim", icon: "planet" },
  { path: "/ogrenci/gorevlerim", label: "Görevlerim", icon: "tasks" },
  { path: "/ogrenci/rozetlerim", label: "Rozetlerim", icon: "trophy" },
  { path: "/ogrenci/oneriler", label: "Sana Önerilenler", icon: "star" },
];
