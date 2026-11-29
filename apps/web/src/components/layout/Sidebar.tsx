import { motion, useReducedMotion } from "motion/react";
import { useState, type ReactNode } from "react";
import { Icon, Sheet, useMediaQuery, type IconName } from "../../ui";

export interface NavItem {
  path: string;
  label: string;
  icon: IconName;
  /** Small count next to the label, e.g. items waiting for review. */
  badge?: number;
  /** Disabled items stay visible but cannot be opened. */
  disabled?: boolean;
}

export interface SidebarProps {
  portalName: string;
  /** Name on the label at the top (student: "Keşif Atlası", teacher: "Gözlem Atlası"). */
  atlasName: string;
  menuLabel: string;
  items: readonly NavItem[];
  currentPath: string;
  /** Persistent companion near the top (student: Kiko). */
  companion?: ReactNode;
  /** Profile card with its menu (both portals). */
  profile: ReactNode;
  switchLink: { href: string; label: string };
}

function SidebarBody({
  portalName,
  atlasName,
  menuLabel,
  items,
  currentPath,
  companion,
  profile,
  switchLink,
  onNavigate,
}: SidebarProps & { onNavigate?: () => void }) {
  const reduced = useReducedMotion();
  return (
    <>
      <div className="sidebar__brand">
        <span className="sidebar__mark" aria-hidden="true">
          <Icon name="planet" />
        </span>
        <span className="sidebar__names">
          <span className="sidebar__label">
            <span className="sidebar__logo">Kiko</span>
            <span className="sidebar__notebook">{atlasName}</span>
          </span>
          <span className="sidebar__portal">{portalName}</span>
        </span>
      </div>
      {companion && <div className="sidebar__companion">{companion}</div>}
      <nav aria-label={menuLabel} className="sidebar__nav">
        <ul className="nav">
          {items.map((item) => {
            const current = item.path === currentPath;
            const content = (
              <>
                {current && (
                  <motion.span
                    layoutId={`nav-indicator-${menuLabel}`}
                    className="nav__indicator"
                    aria-hidden="true"
                    transition={{ duration: reduced ? 0 : 0.22, ease: [0.22, 1, 0.36, 1] }}
                  />
                )}
                <span className="nav__icon">
                  <Icon name={item.icon} />
                </span>
                <span className="nav__label">{item.label}</span>
                {item.badge !== undefined && item.badge > 0 && (
                  <span className="nav__badge">
                    {item.badge}
                    <span className="sr-only"> bekliyor</span>
                  </span>
                )}
              </>
            );
            return (
              <li key={item.path}>
                {item.disabled ? (
                  <span className="nav__link nav__link--disabled" aria-disabled="true">
                    {content}
                  </span>
                ) : (
                  <a
                    className="nav__link"
                    href={`#${item.path}`}
                    aria-current={current ? "page" : undefined}
                    onClick={onNavigate}
                  >
                    {content}
                  </a>
                )}
              </li>
            );
          })}
        </ul>
      </nav>
      <div className="sidebar__footer">
        <a className="sidebar__switch" href={switchLink.href} onClick={onNavigate}>
          <Icon name="swap" />
          <span>{switchLink.label}</span>
        </a>
        {profile}
      </div>
    </>
  );
}

/** The navigation panel shared by both portals: a side panel on wide screens, a top bar + drawer on phones. */
export function Sidebar(props: SidebarProps) {
  const compact = useMediaQuery("(max-width: 767px)");
  const [open, setOpen] = useState(false);

  if (!compact) {
    return (
      <aside className="sidebar">
        <SidebarBody {...props} />
      </aside>
    );
  }

  return (
    <header className="topbar">
      <button
        type="button"
        className="icon-btn"
        aria-label="Menüyü aç"
        aria-haspopup="dialog"
        aria-expanded={open}
        onClick={() => setOpen(true)}
      >
        <Icon name="menu" />
      </button>
      <span className="topbar__brand">
        <span className="sidebar__logo">Kiko</span>
        <span className="sidebar__notebook">{props.atlasName}</span>
      </span>
      <span className="topbar__current">{props.items.find((i) => i.path === props.currentPath)?.label ?? "Profilim"}</span>
      <Sheet
        open={open}
        onClose={() => setOpen(false)}
        title={props.portalName}
        description={`${props.menuLabel}, profil ve portal değiştirme seçenekleri.`}
      >
        <div className="sidebar sidebar--sheet">
          <SidebarBody {...props} onNavigate={() => setOpen(false)} />
        </div>
      </Sheet>
    </header>
  );
}
