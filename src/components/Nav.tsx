import Link from "next/link";

/**
 * Site navigation.
 *
 * On-page links (data-section) are handled by Scene3D: it cancels the default
 * jump and scrolls to that section's point in the scroll-driven scene. From
 * other pages the same links go to "/#section", and Scene3D jumps there on load.
 *
 * Separate pages (like Shop) are ordinary Next.js links.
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

  return (
    <nav id="nav" className={onHome ? undefined : "show"}>
      {onHome ? (
        <a className="nav-logo" href="#top" data-section="top">
          New Meridian
        </a>
      ) : (
        <Link className="nav-logo" href="/">
          New Meridian
        </Link>
      )}
      <ul className="nav-links">
        {ITEMS.map((item) => (
          <li key={item.label}>
            {"page" in item ? (
              <Link
                href={item.page}
                className={current === item.page ? "active" : undefined}
                aria-current={current === item.page ? "page" : undefined}
              >
                {item.label}
              </Link>
            ) : onHome ? (
              <a href={sectionHref(item.section)} data-section={item.section}>
                {item.label}
              </a>
            ) : (
              <Link href={sectionHref(item.section)}>{item.label}</Link>
            )}
          </li>
        ))}
      </ul>
    </nav>
  );
}
