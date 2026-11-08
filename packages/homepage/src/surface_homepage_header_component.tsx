export interface HomepageNavLink {
  id: string;
  label: string;
  href: string;
  active?: boolean;
}

export interface HomepageUserProfile {
  name: string;
  plan: string;
  initials: string;
}

export interface HomepageHeaderProps {
  brandName: string;
  brandIcon: string;
  queueCount: number;
  navLinks: HomepageNavLink[];
  isMobileMenuOpen: boolean;
  onOpenStudio: () => void;
  onSettings: () => void;
  user?: HomepageUserProfile;
}

/**
 * Passive component surface (role: component): fixed glass header with brand
 * glass badge, capsule nav (active pill + queue badge), settings icon, white
 * studio CTA, and user profile. Holds no business logic; all data flows
 * through props. Consumes --pt-* tokens via inline var(--pt-*) and the
 * shared .pt-glass/.pt-header classes (AES201 row 13 compliant).
 */
export function HomepageHeader({
  brandName,
  brandIcon,
  queueCount,
  navLinks,
  isMobileMenuOpen,
  onOpenStudio,
  onSettings,
  user,
}: HomepageHeaderProps) {
  const queueLabel =
    queueCount === 1 ? "1 item in queue" : `${queueCount} items in queue`;

  const queueBadge =
    queueCount > 0 ? (
      <span className="queue-badge" aria-label={queueLabel}>
        {queueCount}
      </span>
    ) : null;

  return (
    <header
      className="pt-glass pt-header"
      aria-label="Site header"
      data-mobile-menu={isMobileMenuOpen ? "open" : "closed"}
    >
      <div className="pt-header-inner">
        <a className="pt-brand" href="#">
          <span className="pt-brand-badge" aria-hidden="true">
            <span className="material-symbols-outlined">{brandIcon}</span>
          </span>
          <span className="pt-brand-name">{brandName}</span>
        </a>

        <nav className="pt-nav" aria-label="Main navigation">
          {navLinks.map((link) => (
            <span key={link.id} className="pt-nav-item">
              <a
                href={link.href}
                aria-current={link.active ? "page" : undefined}
              >
                {link.label}
              </a>
              {link.id === "queue" ? queueBadge : null}
            </span>
          ))}
        </nav>

        <div className="pt-header-actions">
          <button
            type="button"
            className="pt-icon-btn"
            aria-label="Settings"
            onClick={onSettings}
          >
            <span className="material-symbols-outlined" aria-hidden="true">
              settings
            </span>
          </button>
          <button
            type="button"
            className="pt-btn pt-btn-white"
            aria-label="Buka Studio"
            onClick={onOpenStudio}
            style={{
              minHeight: "2.25rem",
              padding: "0.5rem 1rem",
              fontSize: "0.75rem",
              letterSpacing: "normal",
              textTransform: "none",
              borderRadius: "0.5rem",
            }}
          >
            Buka Studio
            <span
              className="material-symbols-outlined"
              aria-hidden="true"
              style={{ fontSize: "1rem" }}
            >
              arrow_forward
            </span>
          </button>

          {user ? (
            <div className="pt-header-user-group">
              <span className="pt-header-divider" />
              <div className="pt-header-user">
                <div className="pt-header-user-text">
                  <span className="pt-header-user-name">{user.name}</span>
                  <span className="pt-header-user-plan">{user.plan}</span>
                </div>
                <span className="pt-avatar" aria-hidden="true">
                  {user.initials}
                </span>
              </div>
            </div>
          ) : null}
        </div>
      </div>

      {isMobileMenuOpen ? (
        <div className="pt-mobile-menu">
          <nav className="pt-mobile-menu-inner" aria-label="Mobile navigation">
            {navLinks.map((link) => (
              <a
                key={link.id}
                href={link.href}
                aria-current={link.active ? "page" : undefined}
              >
                {link.label}
                {link.id === "queue" ? queueBadge : null}
              </a>
            ))}
          </nav>
        </div>
      ) : null}
    </header>
  );
}
