import type { JSX } from "react";

/**
 * Main canvas panel (role: component). Matches the reference UI:
 * top zoom toolbar, large center preview mockup with live label,
 * bottom quality/resolution/preview/render controls — all inside one
 * flex column so the bottom bar never overlaps the canvas.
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

      <footer className="pt-studio-bottom-bar">
        <div className="pt-studio-bottom-bar-inner">
          <div className="pt-studio-bottom-section">
            <span className="pt-studio-bottom-label">QUALITY</span>
            <div className="pt-studio-bottom-quality-pills">
              <button type="button" className="pt-studio-bottom-pill">
                Low
              </button>
              <button type="button" className="pt-studio-bottom-pill">
                Med
              </button>
              <button type="button" className="pt-studio-bottom-pill pt-studio-bottom-pill-active">
                High
              </button>
            </div>
          </div>

          <div className="pt-studio-bottom-section">
            <span className="pt-studio-bottom-label">RESOLUTION</span>
            <div className="pt-studio-bottom-resolution">
              <button type="button" className="pt-studio-bottom-pill">
                720p
              </button>
              <button type="button" className="pt-studio-bottom-pill pt-studio-bottom-pill-active">
                1080p
              </button>
            </div>
          </div>

          <button
            type="button"
            className="pt-studio-bottom-preview"
            aria-pressed="true"
          >
            <svg
              width="16"
              height="16"
              viewBox="0 0 24 24"
              fill="none"
              aria-hidden="true"
              className="pt-studio-bottom-preview-icon"
            >
              <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="1.5" />
              <path d="M3 12a9 9 0 1018 0" stroke="currentColor" strokeWidth="1.5" />
            </svg>
            Preview
          </button>

          <button type="button" className="pt-studio-bottom-render">
            <span className="material-symbols-outlined">play_arrow</span>
            RENDER
          </button>
        </div>
      </footer>

      <span className="pt-studio-canvas-fps">FPS</span>
    </section>
  );
}