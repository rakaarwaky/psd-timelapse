export interface HomeFooterLink {
  label: string;
  href: string;
}

export interface HomeFooterProps {
  statusLabel?: string;
  quickLinks?: HomeFooterLink[];
  copyright: string;
}

/**
 * Passive component surface (role: component): footer with copyright block,
 * optional quick links, and optional system status. Holds no business logic; all data flows
 * through props. Imports only --pt-* tokens via @shared/common alias and
 * .pt-footer/.pt-footer-* classes (AES201 row 13 compliant).
 */
export function HomeFooter({
  statusLabel,
  quickLinks,
  copyright,
}: HomeFooterProps) {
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
