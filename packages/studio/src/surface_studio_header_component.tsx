import type { JSX } from "react";

/**
 * Passive surface sub-component (role: component). Renders the fixed studio
 * landing header: brand wordmark, capsule nav, settings button, primary CTA,
 * and user chip. Styled from shared `--pt-*` tokens / `.pt-*` classes; no
 * Contract/Agent/Capabilities/Utility imports (AES406).
 */
export interface StudioHeaderProps {
  className?: string;
}

export function StudioHeader({ className }: StudioHeaderProps): JSX.Element {
  const headerClass = className ?? "pt-header";
  return (
    <header className={headerClass} data-testid="studio-header">
      <div className="pt-header-inner">
        <a className="pt-brand" href="/" aria-label="Timelapse Studio home">
          <svg
            className="pt-brand-icon"
            width="20"
            height="20"
            viewBox="0 0 24 24"
            fill="none"
            aria-hidden="true"
          >
            <path
              d="M12 3 4 7v10l8 4 8-4V7l-8-4Zm0 2.3 6 3v6.4l-6 3-6-3V8.3l6-3Z"
              fill="currentColor"
            />
            <circle cx="12" cy="12" r="2.5" fill="currentColor" />
          </svg>
          <span className="pt-brand-wordmark">Timelapse&nbsp;Studio</span>
        </a>

        <nav className="pt-nav" aria-label="Studio navigation">
          <a className="pt-nav-link" href="#home" aria-current="page">
            Home
          </a>
          <a className="pt-nav-link" href="#studio">
            Studio
          </a>
          <a className="pt-nav-link" href="#queue">
            Queue
          </a>
          <a className="pt-nav-link" href="#gallery">
            Gallery
          </a>
        </nav>

        <div className="pt-header-actions">
          <button
            type="button"
            className="pt-icon-button"
            aria-label="Open settings"
          >
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              aria-hidden="true"
            >
              <path
                d="M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6Zm0-6a1 1 0 0 1 .95.68l.4 1.13a7 7 0 0 1 1.24.7l1.16-.35A1 1 0 0 1 18 5.8v1.23l.93.85a7 7 0 0 1 0 1.28L18 10v1.23a1 1 0 0 1-1.25.93l-1.16-.35a7 7 0 0 1-1.24.7l-.4 1.13A1 1 0 0 1 12 14a1 1 0 0 1-.95-.68l-.4-1.13a7 7 0 0 1-1.24-.7l-1.16.35A1 1 0 0 1 7 11.23V10l-.93-.85a7 7 0 0 1 0-1.28L7 7.02V5.8a1 1 0 0 1 1.25-.93l1.16.35a7 7 0 0 1 1.24-.7l.4-1.13A1 1 0 0 1 12 3Z"
                stroke="currentColor"
                strokeWidth="1.5"
              />
            </svg>
          </button>

          <a className="pt-cta" href="#open-studio">
            Buka Studio
          </a>

          <div className="pt-user-chip" aria-label="Signed in as Devin Atelier">
            <span className="pt-user-name">Devin Atelier</span>
            <span className="pt-user-tier">Pro License</span>
          </div>
        </div>
      </div>
    </header>
  );
}
