"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";

/**
 * Site navigation.
 *
 * On-page links (data-section) are handled by Scene3D: it cancels the default
 * jump and scrolls to that section's point in the scroll-driven scene. From
 * other pages the same links go to "/#section", and Scene3D jumps there on load.
 *
 * Separate pages (like Shop) are ordinary Next.js links.
 *
 * Desktop shows the links in a row. On phones (≤720px) they move into a
 * full-screen menu opened from a menu button; the row is hidden.
 */

// Hash name → index into SECTIONS in Scene3D.tsx
export const NAV_SECTIONS = {
  top: 0,
  about: 1,
  music: 3,
  tour: 4,
  connect: 5,
} as const;

type Item =
  | { label: string; section: keyof typeof NAV_SECTIONS }
  | { label: string; page: string };

const ITEMS: Item[] = [
  { label: "About", section: "about" },
  { label: "Music", section: "music" },
  { label: "Tour", section: "tour" },
  { label: "Shop", page: "/shop" },
  { label: "Connect", section: "connect" },
];

export default function Nav({ onHome, current }: { onHome: boolean; current?: string }) {
  const sectionHref = (s: string) => (onHome ? `#${s}` : `/#${s}`);
  const [open, setOpen] = useState(false);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  const close = useCallback(() => setOpen(false), []);

  // While open: lock page scroll, close on Escape, and close if the screen
  // grows past the phone breakpoint (e.g. rotating a tablet).
  useEffect(() => {
    const root = document.documentElement;
    root.classList.toggle("menu-open", open);
    if (!open) return;

    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setOpen(false);
        buttonRef.current?.focus();
      }
    };
    const wide = window.matchMedia("(min-width: 721px)");
    const onWide = () => wide.matches && setOpen(false);

    window.addEventListener("keydown", onKey);
    wide.addEventListener("change", onWide);
    menuRef.current?.querySelector<HTMLElement>("a")?.focus();
    return () => {
      window.removeEventListener("keydown", onKey);
      wide.removeEventListener("change", onWide);
      root.classList.remove("menu-open");
    };
  }, [open]);

  const renderLink = (item: Item, onClick?: () => void) =>
    "page" in item ? (
      <Link
        href={item.page}
        className={current === item.page ? "active" : undefined}
        aria-current={current === item.page ? "page" : undefined}
        onClick={onClick}
      >
        {item.label}
      </Link>
    ) : onHome ? (
      <a href={sectionHref(item.section)} data-section={item.section} onClick={onClick}>
        {item.label}
      </a>
    ) : (
      <Link href={sectionHref(item.section)} onClick={onClick}>
        {item.label}
      </Link>
    );

  return (
    <nav id="nav" className={[onHome ? "" : "show", open ? "open" : ""].join(" ").trim() || undefined}>
      {onHome ? (
        <a className="nav-logo" href="#top" data-section="top" onClick={close}>
          New Meridian
        </a>
      ) : (
        <Link className="nav-logo" href="/" onClick={close}>
          New Meridian
        </Link>
      )}

      {/* Desktop: links in a row */}
      <ul className="nav-links">
        {ITEMS.map((item) => (
          <li key={item.label}>{renderLink(item)}</li>
        ))}
      </ul>

      {/* Phone: menu button + full-screen menu */}
      <button
        ref={buttonRef}
        type="button"
        className="nav-toggle"
        aria-expanded={open}
        aria-controls="nav-menu"
        aria-label={open ? "Close menu" : "Open menu"}
        onClick={() => setOpen((o) => !o)}
      >
        <span className="nav-toggle-line" />
        <span className="nav-toggle-line" />
      </button>

      <div
        id="nav-menu"
        ref={menuRef}
        className="nav-menu"
        aria-hidden={!open}
        inert={!open}
        onClick={(e) => {
          // Tap on the backdrop (not on a link) closes the menu
          if (e.target === e.currentTarget) close();
        }}
      >
        <ul className="nav-menu-links">
          {ITEMS.map((item) => (
            <li key={item.label}>{renderLink(item, close)}</li>
          ))}
        </ul>
        <p className="nav-menu-tag">Progressive Post-Hardcore</p>
      </div>
    </nav>
  );
}
