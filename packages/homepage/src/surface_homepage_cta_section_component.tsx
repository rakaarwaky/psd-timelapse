/**
 * Passive component surface (role: component) — final CTA section.
 *
 * Renders eyebrow, heading, body, primary CTA, and secondary CTA inside an
 * elevated glass panel with a radial glow. Consumes --pt-* tokens only via
 * classes defined in @shared/common; holds no business logic (AES406).
 * AES201 row 13 compliant. AES304: no bypass comments.
 */

import { ctaStyle } from "../../shared/src/common/utility_homepage_cta";
import type { HomepageCta } from "./surface_homepage_hero_view";

export interface HomepageCtaSectionProps {
  eyebrow: string;
  heading: string;
  body: string;
  primaryCta: HomepageCta;
  secondaryCta: HomepageCta;
}

export function HomepageCtaSection({
  eyebrow,
  heading,
  body,
  primaryCta,
  secondaryCta,
}: HomepageCtaSectionProps) {
  return (
    <section
      className="pt-container"
      aria-label="CTA section"
      data-testid="cta-section"
    >
      <div className="pt-cta-panel" data-testid="cta-section-card">
        <span className="pt-eyebrow" data-testid="cta-eyebrow">
          {eyebrow}
        </span>
        <h2 className="pt-cta-heading" data-testid="cta-heading">
          {heading}
        </h2>
        <p className="pt-cta-body" data-testid="cta-body">
          {body}
        </p>
        <div className="pt-cta-buttons" data-testid="cta-buttons">
          <a
            href={primaryCta.href}
            role="button"
            data-testid="cta-primary"
            className="pt-btn pt-btn-white"
            style={ctaStyle(primaryCta.variant)}
          >
            {primaryCta.label}
            <span
              className="material-symbols-outlined"
              aria-hidden="true"
              style={{ fontSize: "1.125rem" }}
            >
              {primaryCta.icon}
            </span>
          </a>
          <a
            href={secondaryCta.href}
            role="button"
            data-testid="cta-secondary"
            className="pt-btn pt-btn-subtle"
            style={ctaStyle(secondaryCta.variant)}
          >
            <span
              className="material-symbols-outlined"
              aria-hidden="true"
              style={{ fontSize: "1.125rem" }}
            >
              {secondaryCta.icon}
            </span>
            {secondaryCta.label}
          </a>
        </div>
      </div>
    </section>
  );
}
