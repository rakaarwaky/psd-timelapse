/**
 * Passive view surface (role: view) — Hero section.
 *
 * Renders tag badge, headline with accent segment, subhead, dual CTA, a
 * metrics bar, and the studio-window mockup (window bar, layer inspector,
 * sequence panel, timeline scrubber). Consumes --pt-* tokens only via inline
 * var(--pt-*) resolved from the @shared/common stylesheet; holds no business
 * logic (AES406). AES201 row 13 compliant. AES304: no bypass comments.
 */

import { ctaStyle } from "../../shared/src/common/utility_homepage_cta";

export interface HomepageCta {
  label: string;
  icon: string;
  href: string;
  variant: "white" | "subtle";
}

export interface HomepageMetric {
  value: string;
  label: string;
}

export interface HomepageHeroProps {
  tag: string;
  headline: string;
  headlineAccent: string;
  subhead: string;
  primaryCta: HomepageCta;
  secondaryCta: HomepageCta;
  metrics: HomepageMetric[];
  canvasLabel: string;
  canvasFps: string;
  canvasStatus: "live" | "idle";
}

/** Static mockup copy — decorative studio chrome, not product data. */
const LAYERS = [
  {
    code: "L08",
    name: "Stitching & Hardware Accents",
    meta: "Opacity: 100% • Blend: Pass Through",
    icon: "check_circle",
  },
  {
    code: "L04",
    name: "Kangaroo Pocket Contour",
    meta: "Vector Shape • Stroke 1.5px",
    icon: "layers",
  },
  {
    code: "L01",
    name: "Base Fleece Silhouette",
    meta: "Master Blueprint Block",
    icon: "lock",
  },
];

const SEQUENCE = [
  { name: "01. Grid Pattern", time: "00:02" },
  { name: "02. Cut Silhouette", time: "00:07" },
  { name: "03. Drop Shoulder", time: "00:14" },
  { name: "04. Screenprint", time: "00:22" },
];

export function HomepageHero({
  tag,
  headline,
  headlineAccent,
  subhead,
  primaryCta,
  secondaryCta,
  metrics,
  canvasLabel,
  canvasFps,
  canvasStatus,
}: HomepageHeroProps) {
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
          </div>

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
        </div>

        <div className="pt-hero-canvas" data-testid="hero-canvas">
          <div className="pt-hero-window">
            <div className="pt-window-bar">
              <div className="pt-window-left">
                <span className="pt-window-dots" aria-hidden="true">
                  <span className="pt-window-dot" />
                  <span className="pt-window-dot" />
                  <span className="pt-window-dot" />
                </span>
                <span
                  className="pt-window-title"
                  data-testid="hero-canvas-label"
                >
                  {canvasLabel}
                </span>
              </div>
              <div className="pt-window-right">
                <span className="pt-window-live">
                  <span className="pt-window-live-dot" aria-hidden="true" />
                  <span data-testid="hero-canvas-status">{canvasStatus}</span>
                  <span> render engine</span>
                </span>
                <span className="pt-window-fps" data-testid="hero-canvas-fps">
                  {canvasFps}
                </span>
              </div>
            </div>

            <div className="pt-window-stage">
              <span className="pt-stage-burst" aria-hidden="true" />
              <span className="pt-stage-art" aria-hidden="true" />
              <span className="pt-stage-grid" aria-hidden="true" />
              <span className="pt-stage-vignette" aria-hidden="true" />

              <div className="pt-layer-stack" aria-hidden="true">
                {LAYERS.map((layer) => (
                  <div key={layer.code} className="pt-layer-card">
                    <span className="pt-layer-code">{layer.code}</span>
                    <span className="pt-layer-body">
                      <span className="pt-layer-name">{layer.name}</span>
                      <span className="pt-layer-meta">{layer.meta}</span>
                    </span>
                    <span className="pt-layer-status">
                      <span className="material-symbols-outlined">
                        {layer.icon}
                      </span>
                    </span>
                  </div>
                ))}
              </div>

              <div className="pt-seq-panel" aria-hidden="true">
                <div className="pt-seq-head">
                  <span className="pt-seq-title">Sequence Order</span>
                  <span className="pt-seq-count">10 Layers</span>
                </div>
                <div className="pt-seq-list">
                  {SEQUENCE.map((step) => (
                    <span key={step.name} className="pt-seq-row">
                      <span>{step.name}</span>
                      <span>{step.time}</span>
                    </span>
                  ))}
                </div>
              </div>

              <span className="pt-mockup-badge" aria-hidden="true">
                1:1 Apparel Mockup
              </span>

              <div className="pt-timeline">
                <div className="pt-timeline-row">
                  <div className="pt-timeline-left">
                    <span className="pt-timeline-play" aria-hidden="true">
                      <span className="material-symbols-outlined">
                        play_arrow
                      </span>
                    </span>
                    <span className="pt-timeline-time">
                      00:14.28 / 00:22.00
                    </span>
                  </div>
                  <div className="pt-timeline-meta" aria-hidden="true">
                    <span>Speed: 1.0x</span>
                    <span className="pt-timeline-dot" />
                    <span className="pt-timeline-quality">
                      Preview Quality: High
                    </span>
                  </div>
                </div>
                <div className="pt-timeline-track" aria-hidden="true">
                  <span className="pt-timeline-fill" />
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
