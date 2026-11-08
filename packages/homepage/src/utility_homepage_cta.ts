/**
 * Shared homepage CTA utility.
 *
 * Holds the `HomepageCta` interface and `ctaStyle()` helper consumed by both
 * `surface_homepage_hero_view.tsx` and `surface_homepage_cta_section_component.tsx`.
 * Pure utility — no React, no business logic (AES404).
 */

export interface HomepageCta {
  label: string;
  icon: string;
  href: string;
  variant: "white" | "subtle";
}

export function ctaStyle(variant: "white" | "subtle") {
  const base = {
    minWidth: "var(--pt-touch-target)",
    minHeight: "var(--pt-touch-target)",
    display: "inline-flex",
    alignItems: "center",
    gap: "0.25rem",
    textDecoration: "none",
    borderRadius: "var(--pt-radius)",
  };
  return variant === "white"
    ? {
        ...base,
        background: "var(--pt-on-background)",
        color: "var(--pt-background)",
        border: "1px solid var(--pt-outline)",
      }
    : {
        ...base,
        background: "transparent",
        color: "var(--pt-on-surface)",
        border: "1px solid var(--pt-outline-variant)",
      };
}
