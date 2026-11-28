import type { ReactNode } from "react";
import { Icon, SketchDefs, type IconName } from "../../ui";
import "./AppShell.css";

export interface NavItem {
  path: string;
  label: string;
  icon: IconName;
  /** Small count next to the label, e.g. items waiting for review. */
  badge?: number;
}

interface Props {
  portalName: string;
  /** Name written on the notebook cover label (student: field journal, teacher: observation sheet). */
  notebookName: string;
  menuLabel: string;
  items: readonly NavItem[];
  currentPath: string;
  /** Persistent companion shown at the top of the sidebar (student: Kiko). */
  sidebarTop?: ReactNode;
  switchLink: { href: string; label: string };
  /** Picks the color theme (tokens.css): student = Baros paper, teacher = calm classroom. */
  theme: "student" | "teacher";
  children: ReactNode;
}

/**
 * The app is a notebook: the sidebar is its cover with index tabs,
 * the main area is the paper page.
 */
export function AppShell({
  portalName,
  notebookName,
  menuLabel,
  items,
  currentPath,
  sidebarTop,
  switchLink,
  theme,
  children,
}: Props) {
  return (
    <div className="shell" data-theme={theme}>
      <SketchDefs />
      <aside className="sidebar">
        <div className="sidebar__brand">
          <span className="sidebar__label">
            <span className="sidebar__logo">Kiko</span>
            <span className="sidebar__notebook">{notebookName}</span>
          </span>
          <span className="sidebar__portal">{portalName}</span>
        </div>
        {sidebarTop && <div className="sidebar__top">{sidebarTop}</div>}
        <nav aria-label={menuLabel}>
          <ul className="nav">
            {items.map((item) => {
              const current = item.path === currentPath;
              return (
                <li key={item.path}>
                  <a
                    className="nav__link"
                    href={`#${item.path}`}
                    aria-current={current ? "page" : undefined}
                  >
                    <Icon name={item.icon} />
                    <span className="nav__label">{item.label}</span>{" "}
                    {item.badge !== undefined && item.badge > 0 && (
                      <span className="nav__badge">
                        {item.badge}
                        <span className="sr-only"> bekliyor</span>
                      </span>
                    )}
                  </a>
                </li>
              );
            })}
          </ul>
        </nav>
        <a className="sidebar__switch" href={switchLink.href}>
          <Icon name="swap" />
          <span>{switchLink.label}</span>
        </a>
      </aside>
      <main className="shell__main">
        <div className="shell__content">{children}</div>
      </main>
    </div>
  );
}
