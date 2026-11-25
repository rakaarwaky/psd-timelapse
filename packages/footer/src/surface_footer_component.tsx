export interface FooterLink {
  label: string;
  href: string;
}

export interface FooterProps {
  /** System status label next to the status dot. */
  statusLabel?: string;
  /** Navigation links rendered in the centre column. */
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
  statusLabel = "",
  quickLinks = [],
  copyright,
}: FooterProps) {
  const hasStatus = statusLabel.trim().length > 0;

  // Empty state (DESIGN DS-FOOTER-003): no quick links, no status label, and
  // no copyright — fires only when the footer has nothing to display.
  if (quickLinks.length === 0 && !hasStatus && !copyright.trim()) {
    return (
      <footer className="pt-footer" aria-label="Site footer">
        <div className="pt-glass-card" role="status">
          Nothing to show here yet
        </div>
      </footer>
    );
  }

  return (
    <footer className="pt-footer" aria-label="Site footer">
      <div className="pt-footer-inner">
        <div className="pt-footer-copy">
          <span>{copyright}</span>
        </div>

        {quickLinks.length > 0 ? (
          <nav className="quick-links" aria-label="Quick links">
            <ul className="pt-footer-links quick-links-list">
              {quickLinks.map((link, index) => {
                const isExternal = link.href.startsWith("http");
                return (
                  <li key={`${link.href}-${index}`} className="quick-link-item">
                    <a
                      href={link.href}
                      className="quick-link"
                      {...(isExternal
                        ? { target: "_blank", rel: "noopener noreferrer" }
                        : {})}
                    >
                      {link.label}
                      {isExternal ? (
                        <>
                          <span className="pt-visually-hidden">
                            (opens in new tab)
                          </span>
                          <span aria-hidden="true" className="quick-link-ext">
                            {" "}↗
                          </span>
                        </>
                      ) : null}
                    </a>
                  </li>
                );
              })}
            </ul>
          </nav>
        ) : null}

        {hasStatus ? (
          <div
            className="pt-footer-status"
            aria-label="System status"
          >
            <span
              className="pt-status-dot"
              aria-hidden="true"
            />
            <span>{statusLabel}</span>
          </div>
        ) : null}
      </div>
    </footer>
  );
}
