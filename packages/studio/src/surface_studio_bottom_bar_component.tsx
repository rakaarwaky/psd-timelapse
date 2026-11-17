import type { JSX } from "react";

/**
 * Bottom control bar (role: component). Matches the reference UI:
 * Quality pills (Low/Med/High), Resolution selector (720p/1080p),
 * Preview button with toggle, RENDER button.
 */
export interface StudioBottomBarProps {
  className?: string;
  onPreview?: () => void;
}

export function StudioBottomBar({
  className,
  onPreview,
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
          onClick={onPreview}
          aria-label="Preview rendered result"
          title="Preview rendered result"
        >
          <span
            className="material-symbols-outlined"
            style={{ fontSize: "18px", color: "#8b919d" }}
          >
            visibility
          </span>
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