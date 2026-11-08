export interface HomepageFooterLink {
  label: string;
  href: string;
}

export interface HomepageFooterProps {
  statusLabel: string;
  quickLinks: HomepageFooterLink[];
  copyright: string;
}

/**
 * Passive component surface (role: component): footer with status, quick links,
 * and copyright. Holds no business logic; all data flows through props.
 * Imports only --pt-* tokens via @shared/common alias and .pt-glass/.pt-glass-card
 * classes (AES201 row 13 compliant).
 */
export function HomepageFooter({
  statusLabel,
  quickLinks,
  copyright,
}: HomepageFooterProps) {
  return (
    <footer className="pt-glass-card" aria-label="Site footer">
      <div
        className="footer-inner"
        style={{
          display: "grid",
          gridTemplateColumns: "1fr auto 1fr",
          gap: "var(--pt-gutter)",
          padding: `var(--pt-space-lg) var(--pt-space-xl)`,
          alignItems: "center",
          borderTop: `1px solid var(--pt-outline-variant)`,
        }}
      >
        <div className="footer-status" aria-label="System status">
          <span
            className="status-dot"
            aria-hidden="true"
            style={{
              display: "inline-block",
              width: "8px",
              height: "8px",
              borderRadius: "var(--pt-radius-full)",
              background: "var(--pt-primary-container)",
              marginRight: "var(--pt-space-xs)",
            }}
          />
          <span
            className="status-label"
            style={{
              fontSize: "var(--pt-text-body-sm)",
              color: "var(--pt-on-surface-variant)",
              fontFamily: "var(--pt-font-sans)",
            }}
          >
            {statusLabel}
          </span>
        </div>

        <nav className="quick-links" aria-label="Quick links">
          <ul
            className="quick-links-list"
            style={{
              display: "flex",
              gap: "var(--pt-space-md)",
              listStyle: "none",
              margin: 0,
              padding: 0,
              justifyContent: "center",
            }}
          >
            {quickLinks.map((link) => (
              <li key={link.href} className="quick-link-item">
                <a
                  href={link.href}
                  className="quick-link"
                  style={{
                    fontSize: "var(--pt-text-body-sm)",
                    color: "var(--pt-on-surface-variant)",
                    textDecoration: "none",
                    fontFamily: "var(--pt-font-sans)",
                  }}
                  onClick={() => {
                    // Anchor navigation; no business logic in passive surface.
                  }}
                >
                  {link.label}
                </a>
              </li>
            ))}
          </ul>
        </nav>

        <div className="footer-copyright" aria-label="Copyright">
          <span
            className="copyright-text"
            style={{
              fontSize: "var(--pt-text-code-path)",
              color: "var(--pt-muted)",
              fontFamily: "var(--pt-font-mono)",
              textAlign: "right",
            }}
          >
            {copyright}
          </span>
        </div>
      </div>
    </footer>
  );
}
