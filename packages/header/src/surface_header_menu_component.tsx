/**
 * Shared header menu (AES surface layer).
 *
 * Reusable glass header used by all 4 pages (Home, Studio, Queue, Gallery).
 * Renders brand badge, capsule nav with active pill + queue badge, and a
 * glass login/logout action (no hardcoded profile chip). All data flows
 * through props (passive, no business logic). Consumes --pt-* tokens.
 */

export interface NavLink {
  id: string;
  label: string;
  href: string;
  active?: boolean;
}

export interface UserProfile {
  name: string;
  plan: string;
  initials: string;
}

export interface HeaderMenuProps {
  brandName: string;
  brandIcon: string;
  queueCount: number;
  navLinks: NavLink[];
  isMobileMenuOpen: boolean;
  /** Parent-owned callback to toggle the mobile menu. Renders a toggle control when provided. */
  onMenuToggle?: () => void;
  /** Retained for backward compatibility; profile chip is no longer rendered. */
  user?: UserProfile;
  /** Active page identifier — controls aria-current on nav links. */
  activePage?: string;
  /** When true, renders a glass "Log out" action; when false, a glass "Log in". */
  isLoggedIn?: boolean;
  /** Fires when the user chooses "Log in". */
  onLogin?: () => void;
  /** Fires when the user chooses "Log out". */
  onLogout?: () => void;
}

/**
 * Shared glass header component. Same visual style as home header:
 * fixed glass bar with brand badge, capsule nav, and a glass login/logout action.
 */
export function HeaderMenu({
  brandName,
  brandIcon,
  queueCount,
  navLinks,
  isMobileMenuOpen,
  onMenuToggle,
  activePage,
  isLoggedIn = false,
  onLogin,
  onLogout,
}: HeaderMenuProps) {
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

        {onMenuToggle ? (
          <button
            type="button"
            className="pt-header-menu-toggle"
            aria-expanded={isMobileMenuOpen}
            aria-label={isMobileMenuOpen ? "Close menu" : "Open menu"}
            onClick={onMenuToggle}
          >
            <span className="material-symbols-outlined" aria-hidden="true">
              {isMobileMenuOpen ? "close" : "menu"}
            </span>
          </button>
        ) : null}

        <nav className="pt-nav" aria-label="Main navigation">
          {navLinks.map((link) => (
            <span key={link.id} className="pt-nav-item">
              <a
                href={link.href}
                aria-current={
                  link.active || link.id === activePage ? "page" : undefined
                }
              >
                {link.label}
              </a>
              {link.id === "queue" ? queueBadge : null}
            </span>
          ))}
        </nav>

        <div className="pt-header-actions">
          {isLoggedIn ? (
            <button
              type="button"
              className="pt-header-login pt-glass"
              onClick={onLogout}
              aria-label="Log out"
            >
              Log out
            </button>
          ) : (
            <button
              type="button"
              className="pt-header-login pt-glass"
              onClick={onLogin}
              aria-label="Log in"
            >
              Log in
            </button>
          )}
        </div>
      </div>

      {isMobileMenuOpen ? (
        <div className="pt-mobile-menu">
          <nav className="pt-mobile-menu-inner" aria-label="Mobile navigation">
            {navLinks.map((link) => (
              <a
                key={link.id}
                href={link.href}
                aria-current={
                  link.active || link.id === activePage ? "page" : undefined
                }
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
