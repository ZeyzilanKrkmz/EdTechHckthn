import type { ReactNode } from "react";
import "./AppShell.css";

export type { NavItem } from "./Sidebar";

/**
 * Page frame: the sidebar on the left, the page on the right.
 * Both portals use it; the theme only decides which portal label and data-theme apply.
 */
export function AppShell({
  sidebar,
  theme,
  children,
}: {
  sidebar: ReactNode;
  theme: "student" | "teacher";
  children: ReactNode;
}) {
  return (
    <div className="shell" data-theme={theme}>
      {sidebar}
      <main className="shell__main">
        <div className="shell__content">{children}</div>
      </main>
    </div>
  );
}
