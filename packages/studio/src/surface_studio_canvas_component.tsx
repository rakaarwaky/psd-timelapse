import type { JSX } from "react";

import {
  LayerDecompositionInspector,
} from "./surface_studio_layer_inspector_component";
import {
  TimelineScrubControl,
} from "./surface_studio_timeline_component";

/**
 * Passive surface sub-component (role: component). Renders the glass studio
 * canvas mockup: window chrome, live-render pill, hero art placeholder,
 * floating layer inspector (left), and timeline scrub bar (bottom). Styled
 * from shared `--pt-*` tokens / `.pt-*` classes; no architectural imports
 * (AES406).
 */
export interface StudioCanvasMockupProps {
  className?: string;
}

export function StudioCanvasMockup({
  className,
}: StudioCanvasMockupProps): JSX.Element {
  return (
    <section
      className={className ?? "pt-canvas-mockup pt-glass-card"}
      aria-label="Studio canvas mockup"
      data-testid="studio-canvas-mockup"
    >
      <div className="pt-canvas-chrome">
        <span className="pt-canvas-title">
          STUDIO_CANVAS&nbsp;//&nbsp;URBAN_UTILITY_HOODIE.psd
        </span>
        <span className="pt-canvas-live-pill" role="status">
          1080p&thinsp;•&thinsp;60fps
        </span>
      </div>

      <div className="pt-canvas-stage">
        <div
          className="pt-canvas-hero-art"
          role="img"
          aria-label="Hero render preview: urban utility hoodie timelapse"
        >
          <svg
            width="48"
            height="48"
            viewBox="0 0 24 24"
            fill="none"
            aria-hidden="true"
            className="pt-canvas-hero-placeholder"
          >
            <rect
              x="3"
              y="3"
              width="18"
              height="18"
              rx="3"
              stroke="currentColor"
              strokeWidth="1.2"
            />
            <circle cx="8.5" cy="8.5" r="1.75" fill="currentColor" />
            <path
              d="m3 17 5-5 4 4 3-3 6 6"
              stroke="currentColor"
              strokeWidth="1.2"
              strokeLinejoin="round"
              fill="none"
            />
          </svg>
        </div>

        <LayerDecompositionInspector />
      </div>

      <TimelineScrubControl />
    </section>
  );
}
