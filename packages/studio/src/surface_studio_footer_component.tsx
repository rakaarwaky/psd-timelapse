import type { JSX } from "react";

/**
 * Passive surface sub-component (role: component). Renders the studio landing
 * footer: copyright line, monospace quick links, and a live status dot.
 * Styled from shared `--pt-*` tokens / `.pt-*` classes; no architectural
 * imports (AES406).
 */
export interface StudioFooterProps {
  className?: string;
}

export function StudioFooter({ className }: StudioFooterProps): JSX.Element {
  return (
    <footer
      className={className ?? "pt-studio-footer"}
      aria-label="Studio footer"
      data-testid="studio-footer"
    >
      <div className="pt-footer-inner">
        <p className="pt-footer-copyright">
          © 2026 Timelapse Studio · All rights reserved
        </p>

        <nav
          className="pt-footer-links"
          aria-label="Footer quick links"
        >
          <a className="pt-footer-link" href="#docs">
            docs
          </a>
          <a className="pt-footer-link" href="#api">
            api
          </a>
          <a className="pt-footer-link" href="#changelog">
            changelog
          </a>
          <a className="pt-footer-link" href="#license">
            license
          </a>
        </nav>

        <div className="pt-footer-status" role="status">
          <span className="pt-status-dot" aria-hidden="true" />
          <span>All systems operational</span>
        </div>
      </div>
    </footer>
  );
}
