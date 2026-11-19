export interface HomeNavLink {
  id: string;
  label: string;
  href: string;
  active?: boolean;
}

export interface HomeUserProfile {
  name: string;
  plan: string;
  initials: string;
}

export interface HomeHeaderProps {
  brandName: string;
  brandIcon: string;
  queueCount: number;
  navLinks: HomeNavLink[];
  isMobileMenuOpen: boolean;
  user?: HomeUserProfile;
}

/**
 * Passive component surface (role: component): fixed glass header with brand
 * glass badge, capsule nav (active pill + queue badge), and user profile.
 * Holds no business logic; all data flows through props. Consumes --pt-*
 * tokens via inline var(--pt-*) and the shared .pt-glass/.pt-header classes
 * (AES201 row 13 compliant).
 */
export function HomeHeader({
  brandName,
  brandIcon,
  queueCount,
  navLinks,
  isMobileMenuOpen,
  user,
}: HomeHeaderProps) {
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
          {user ? (
            <div className="pt-header-user-group">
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
