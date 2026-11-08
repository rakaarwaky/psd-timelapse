import type { JSX } from "react";

/**
 * Passive surface sub-component (role: component). Renders the closing CTA
 * banner: heading, sub-copy, and two CTA buttons (Open Studio / Explore).
 * Styled from shared `--pt-*` tokens / `.pt-*` classes; no architectural
 * imports (AES406).
 */
export interface CTABannerProps {
  className?: string;
}

export function CTABanner({ className }: CTABannerProps): JSX.Element {
  return (
    <section
      className={className ?? "pt-cta-banner pt-glass-elevated"}
      aria-label="Call to action"
      data-testid="cta-banner"
    >
      <h2 className="pt-cta-headline">
        Ready to turn your next PSD into a timelapse?
      </h2>
      <p className="pt-cta-subtext">
        Pro License · cloud render · no timeline software.
      </p>
      <div className="pt-cta-actions">
        <a className="pt-cta pt-cta-primary" href="#open-studio">
          Open Studio
        </a>
        <a className="pt-cta pt-cta-subtle" href="#explore">
          Explore
        </a>
      </div>
    </section>
  );
}
