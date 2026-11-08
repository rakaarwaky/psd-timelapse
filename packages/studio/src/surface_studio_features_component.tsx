import type { JSX } from "react";

/**
 * Passive surface sub-component (role: component). Renders the three-card
 * feature grid: Instant PSD Parsing, Layer Sequencing, Cinematic Export.
 * Each card is a glass panel with an inline SVG icon. Styled from shared
 * `--pt-*` tokens / `.pt-*` classes; no architectural imports (AES406).
 */
export interface FeatureGridProps {
  className?: string;
}

export function FeatureGrid({ className }: FeatureGridProps): JSX.Element {
  return (
    <section
      className={className ?? "pt-feature-grid pt-grid"}
      aria-label="Studio features"
      data-testid="feature-grid"
    >
      <div className="pt-feature-card pt-glass-card">
        <svg
          className="pt-feature-icon"
          width="28"
          height="28"
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <path
            d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9l-6-6Z"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinejoin="round"
          />
          <path d="M14 3v6h6" stroke="currentColor" strokeWidth="1.5" />
          <path
            d="M9 14h6M9 17h6"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
          />
        </svg>
        <h3 className="pt-feature-title">Instant PSD Parsing</h3>
        <p className="pt-feature-body">
          Drop in a layered PSD and get a full layer tree — names, masks,
          blend modes, effects — back in under two seconds.
        </p>
      </div>

      <div className="pt-feature-card pt-glass-card">
        <svg
          className="pt-feature-icon"
          width="28"
          height="28"
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <path
            d="m12 3 9 5-9 5-9-5 9-5Z"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinejoin="round"
          />
          <path
            d="m3 12 9 5 9-5"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinejoin="round"
          />
          <path
            d="m3 17 9 5 9-5"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinejoin="round"
          />
        </svg>
        <h3 className="pt-feature-title">Layer Sequencing</h3>
        <p className="pt-feature-body">
          Drag layers into cinematic order; Timelapse builds the timeline,
          easing curves, and camera moves automatically.
        </p>
      </div>

      <div className="pt-feature-card pt-glass-card">
        <svg
          className="pt-feature-icon"
          width="28"
          height="28"
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <rect
            x="3"
            y="4"
            width="18"
            height="16"
            rx="2.5"
            stroke="currentColor"
            strokeWidth="1.5"
          />
          <path
            d="m10 9 5 3-5 3V9Z"
            fill="currentColor"
          />
          <path
            d="M7 20h4"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
          />
        </svg>
        <h3 className="pt-feature-title">Cinematic Export</h3>
        <p className="pt-feature-body">
          One click renders a 1080p&nbsp;60&nbsp;FPS H.264 MP4 — no timeline
          software, no re-timing, no re-export.
        </p>
      </div>
    </section>
  );
}
