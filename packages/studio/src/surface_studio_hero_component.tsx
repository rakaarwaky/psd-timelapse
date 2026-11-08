import type { JSX } from "react";

/**
 * Passive surface sub-component (role: component). Renders the hero section:
 * headline, subhead, dual CTA buttons, and metrics pill bar. Styled from
 * shared `--pt-*` tokens / `.pt-*` classes; no architectural imports (AES406).
 */
export interface StudioHeroProps {
  className?: string;
}

export function StudioHero({ className }: StudioHeroProps): JSX.Element {
  return (
    <section
      className={className ?? "pt-hero"}
      aria-label="Studio hero"
      data-testid="studio-hero"
    >
      <h1 className="pt-hero-headline">
        Turn Layered PSD Into Cinematic Timelapse
      </h1>
      <p className="pt-hero-subhead">
        Upload a layered Photoshop document, order the layers, and render a
        crisp MP4 in seconds — no timeline software required.
      </p>

      <div className="pt-hero-actions">
        <a className="pt-cta pt-cta-primary" href="#open-studio">
          Open Studio
        </a>
        <a className="pt-cta pt-cta-subtle" href="#examples">
          Examples
        </a>
      </div>

      <div className="pt-metrics-bar" aria-label="Render metrics">
        <span className="pt-metrics-pill">
          <svg
            width="14"
            height="14"
            viewBox="0 0 24 24"
            fill="none"
            aria-hidden="true"
          >
            <path
              d="M13 2 4.09 12.93a1 1 0 0 0 .77 1.64H11l-1 8 8.91-10.93A1 1 0 0 0 18.14 10H12l1-8Z"
              fill="currentColor"
            />
          </svg>
          60 FPS
        </span>
        <span className="pt-metrics-pill">
          <svg
            width="14"
            height="14"
            viewBox="0 0 24 24"
            fill="none"
            aria-hidden="true"
          >
            <rect
              x="3"
              y="5"
              width="18"
              height="14"
              rx="2"
              stroke="currentColor"
              strokeWidth="1.5"
            />
            <path d="M3 15h18" stroke="currentColor" strokeWidth="1.5" />
          </svg>
          1080p
        </span>
        <span className="pt-metrics-pill">
          <svg
            width="14"
            height="14"
            viewBox="0 0 24 24"
            fill="none"
            aria-hidden="true"
          >
            <circle
              cx="12"
              cy="12"
              r="9"
              stroke="currentColor"
              strokeWidth="1.5"
            />
            <path
              d="M12 7v5l3 3"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinecap="round"
            />
          </svg>
          &lt; 15s cloud render
        </span>
      </div>
    </section>
  );
}
