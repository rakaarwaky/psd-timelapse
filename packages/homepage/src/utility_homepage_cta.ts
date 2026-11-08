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

const base = {
  minWidth: "var(--pt-touch-target)",
  minHeight: "var(--pt-touch-target)",
  display: "inline-flex",
  alignItems: "center",
  justifyContent: "center",
  gap: "0.5rem",
  textDecoration: "none",
  borderRadius: "0.5rem",
  padding: "0.625rem 1.5rem",
  fontSize: "0.75rem",
  fontWeight: 600,
  letterSpacing: "0.05em",
  textTransform: "uppercase",
  lineHeight: 1,
  cursor: "pointer",
  transition:
    "transform 0.2s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.2s cubic-bezier(0.16, 1, 0.3, 1)",
};

export function ctaStyle(variant: "white" | "subtle") {
  return variant === "white"
    ? {
        ...base,
        background: "var(--pt-on-background)",
        color: "var(--pt-background)",
        border: "1px solid var(--pt-outline)",
        borderColor: "transparent",
        boxShadow: "0 8px 24px rgba(0, 0, 0, 0.3)",
      }
    : {
        ...base,
        background: "transparent",
        color: "var(--pt-on-surface)",
        border: "1px solid var(--pt-outline-variant)",
      };
}
