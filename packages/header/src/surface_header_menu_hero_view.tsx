/**
 * Shared hero section (AES surface layer).
 *
 * Reusable hero from the homepage, usable on all 4 pages. Renders tag badge,
 * headline with accent segment, subhead, dual CTA, and metrics bar. Passive
 * component — all data flows through props.
 */

import { ctaStyle } from "../../shared/src/common/utility_homepage_cta";

export interface HeroCta {
  label: string;
  icon: string;
  href: string;
  variant: "white" | "subtle";
}

export interface HeroMetric {
  value: string;
  label: string;
}

export interface HeaderMenuHeroProps {
  tag: string;
  headline: string;
  headlineAccent: string;
  subhead: string;
  primaryCta?: HeroCta;
  secondaryCta?: HeroCta;
  metrics?: HeroMetric[];
}

/**
 * Shared hero section. Renders the homepage-style hero with tag badge,
 * headline, subhead, dual CTA, and optional metrics bar.
 */
export function HeaderMenuHero({
  tag,
  headline,
  headlineAccent,
  subhead,
  primaryCta,
  secondaryCta,
  metrics,
}: HeaderMenuHeroProps) {
  return (
    <section className="pt-container" aria-label="Hero" data-testid="hero">
      <div className="pt-hero">
        <div className="pt-hero-copy" data-testid="hero-card">
          <span className="pt-hero-tag" data-testid="hero-tag">
            <span className="pt-hero-tag-dot" aria-hidden="true" />
            {tag}
          </span>

          <h1 className="pt-hero-headline" data-testid="hero-headline">
            <span className="pt-hero-headline-line">{headline}</span>{" "}
            <span className="pt-hero-headline-accent">{headlineAccent}</span>
          </h1>

          <p className="pt-hero-subhead" data-testid="hero-subhead">
            {subhead}
          </p>

          {primaryCta !== undefined ? (
            <div className="pt-hero-ctas" data-testid="hero-ctas">
              <a
                href={primaryCta.href}
                role="button"
                data-testid="hero-primary-cta"
                className="pt-btn pt-btn-white"
                style={ctaStyle(primaryCta.variant)}
              >
                <span
                  className="material-symbols-outlined"
                  aria-hidden="true"
                  style={{ fontSize: "1.125rem" }}
                >
                  {primaryCta.icon}
                </span>
                {primaryCta.label}
              </a>
              {secondaryCta !== undefined ? (
                <a
                  href={secondaryCta.href}
                  role="button"
                  data-testid="hero-secondary-cta"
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
              ) : null}
            </div>
          ) : null}

          {metrics !== undefined && metrics.length > 0 ? (
            <div className="pt-hero-metrics" data-testid="hero-metrics">
              {metrics.map((m) => (
                <div
                  key={m.label}
                  className="pt-hero-metric"
                  data-testid="hero-metric"
                >
                  <span
                    className="pt-hero-metric-value"
                    data-testid="hero-metric-value"
                  >
                    {m.value}
                  </span>
                  <span
                    className="pt-hero-metric-label"
                    data-testid="hero-metric-label"
                  >
                    {m.label}
                  </span>
                </div>
              ))}
            </div>
          ) : null}
        </div>
      </div>
    </section>
  );
}