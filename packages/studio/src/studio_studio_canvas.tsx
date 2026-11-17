import type { JSX } from "react";

/**
 * Main canvas panel (role: component). Matches the reference UI:
 * top zoom toolbar, large center preview mockup with live label,
 * bottom-left FPS chip.
 */
export interface StudioCanvasProps {
  className?: string;
}

export function StudioCanvas({
  className,
}: StudioCanvasProps): JSX.Element {
  return (
    <section
      className={className ?? "pt-studio-canvas"}
      aria-label="Studio canvas"
      data-testid="studio-canvas"
    >
      <div className="pt-studio-canvas-header">
        <div className="pt-studio-canvas-toolbar">
          <button type="button" className="pt-studio-canvas-btn">
            −
          </button>
          <span className="pt-studio-canvas-zoom">78%</span>
          <button type="button" className="pt-studio-canvas-btn">+</button>
          <button type="button" className="pt-studio-canvas-btn">
            Fit
          </button>
          <span className="pt-studio-canvas-divider">100%</span>
          <span className="pt-studio-canvas-divider">⌘</span>
        </div>
      </div>

      <div className="pt-studio-canvas-stage">
        <div className="pt-studio-canvas-frame">
          <div className="pt-studio-canvas-preview">
            <svg
              width="64"
              height="64"
              viewBox="0 0 24 24"
              fill="none"
              aria-hidden="true"
              className="pt-studio-canvas-icon"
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
            <span className="pt-studio-canvas-label">img</span>
          </div>
          <span className="pt-studio-canvas-chip">LIVE PREVIEW · 3000 × 3000 PX</span>
        </div>
      </div>

      <span className="pt-studio-canvas-fps">FPS</span>
    </section>
  );
}