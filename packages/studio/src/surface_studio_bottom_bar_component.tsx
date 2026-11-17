import type { JSX } from "react";

/**
 * Bottom control bar (role: component). Matches the reference UI:
 * Quality pills (Low/Med/High), Resolution selector (720p/1080p),
 * Preview button with toggle, RENDER button.
 */
export interface StudioBottomBarProps {
  className?: string;
}

export function StudioBottomBar({
  className,
}: StudioBottomBarProps): JSX.Element {
  return (
    <footer
      className={className ?? "pt-studio-bottom-bar"}
      aria-label="Studio bottom controls"
      data-testid="studio-bottom-bar"
    >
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
  );
}