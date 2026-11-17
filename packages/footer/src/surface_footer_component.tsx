export interface FooterLink {
  label: string;
  href: string;
}

export interface FooterProps {
  /** Optional system status label next to the green dot. */
  statusLabel?: string;
  /** Optional navigation links rendered in the centre column. */
  quickLinks?: FooterLink[];
  /** Copyright line, e.g. "© 2026 PSD Timelapse". */
  copyright: string;
}

/**
 * Passive component surface (role: component): shared site footer with
 * copyright block, optional quick links, and optional system-status indicator.
 * Holds no business logic; all data flows through props. Uses .pt-footer / .pt-footer-*
 * classes from shared/src/common/styles.css (AES406 passive).
 */
export function Footer({
  statusLabel,
  quickLinks,
  copyright,
}: FooterProps) {
  return (
    <footer className="pt-footer" aria-label="Site footer">
      <div className="pt-footer-inner">
        <div className="pt-footer-copy">
          <span>{copyright}</span>
        </div>

        {quickLinks && quickLinks.length > 0 ? (
          <nav className="quick-links" aria-label="Quick links">
            <ul className="pt-footer-links quick-links-list">
              {quickLinks.map((link) => (
                <li key={link.href} className="quick-link-item">
                  <a href={link.href} className="quick-link">
                    {link.label}
                  </a>
                </li>
              ))}
            </ul>
          </nav>
        ) : null}

        {statusLabel ? (
          <div
            className="footer-status pt-footer-status"
            aria-label="System status"
          >
            <span className="pt-status-dot status-dot" aria-hidden="true" />
            <span className="status-label">{statusLabel}</span>
          </div>
        ) : null}
      </div>
    </footer>
  );
}
