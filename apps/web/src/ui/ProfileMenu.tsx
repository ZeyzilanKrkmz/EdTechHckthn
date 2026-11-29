import { useEffect, useId, useRef, useState, type KeyboardEvent, type ReactNode } from "react";
import { Icon, type IconName } from "./Icon";
import "./ProfileMenu.css";

export interface ProfileMenuItem {
  id: string;
  label: string;
  icon: IconName;
  onSelect: () => void;
  /** Visually separated, used for "Çıkış yap". */
  danger?: boolean;
}

const ITEMS = '[role="menuitem"]';

/**
 * Profile card that opens a keyboard-operable menu (WAI-ARIA menu button pattern):
 * Enter/Space/ArrowDown open, arrows move, Home/End jump, Escape closes and returns focus.
 */
export function ProfileMenu({
  avatar,
  name,
  subtitle,
  extra,
  items,
  triggerLabel,
}: {
  avatar: ReactNode;
  name: string;
  subtitle: string;
  /** Extra lines under the card (e.g. a progress bar). */
  extra?: ReactNode;
  items: readonly ProfileMenuItem[];
  triggerLabel: string;
}) {
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const menuId = useId();

  const nodes = () => Array.from(root.current?.querySelectorAll<HTMLElement>(ITEMS) ?? []);
  const focusItem = (index: number) => {
    const list = nodes();
    if (list.length) list[(index + list.length) % list.length].focus();
  };

  useEffect(() => {
    if (!open) return;
    nodes()[0]?.focus();
    const onPointer = (e: MouseEvent) => {
      if (!root.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", onPointer);
    return () => document.removeEventListener("mousedown", onPointer);
  }, [open]);

  const close = () => {
    setOpen(false);
    trigger.current?.focus();
  };

  const onMenuKey = (e: KeyboardEvent) => {
    const at = nodes().indexOf(document.activeElement as HTMLElement);
    const move = (target: number) => {
      e.preventDefault();
      focusItem(target);
    };
    if (e.key === "Escape") {
      e.preventDefault();
      close();
    } else if (e.key === "ArrowDown") move(at + 1);
    else if (e.key === "ArrowUp") move(at - 1);
    else if (e.key === "Home") move(0);
    else if (e.key === "End") move(-1);
    else if (e.key === "Tab") setOpen(false);
  };

  return (
    <div className="pmenu" ref={root}>
      {extra && <div className="pmenu__extra">{extra}</div>}
      <button
        ref={trigger}
        type="button"
        className="pmenu__trigger"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={open ? menuId : undefined}
        onClick={() => setOpen((v) => !v)}
        onKeyDown={(e) => {
          if (e.key === "ArrowDown" && !open) {
            e.preventDefault();
            setOpen(true);
          }
        }}
      >
        <span className="pmenu__avatar">{avatar}</span>
        <span className="pmenu__who">
          <span className="pmenu__name">{name}</span>
          <span className="pmenu__sub">{subtitle}</span>
          <span className="sr-only">. Profil menüsünü aç</span>
        </span>
        <span className={`pmenu__chev${open ? " pmenu__chev--open" : ""}`}>
          <Icon name="chevron" />
        </span>
      </button>
      {open && (
        <div id={menuId} className="pmenu__list" role="menu" aria-label={triggerLabel} onKeyDown={onMenuKey}>
          {items.map((item) => (
            <button
              key={item.id}
              type="button"
              role="menuitem"
              tabIndex={-1}
              className={`pmenu__item${item.danger ? " pmenu__item--danger" : ""}`}
              onClick={() => {
                item.onSelect();
                close();
              }}
            >
              <Icon name={item.icon} />
              <span>{item.label}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
