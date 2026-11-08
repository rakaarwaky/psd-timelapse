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
  user?: HomepageUserProfile;
  isMobileMenuOpen: boolean;
  onOpenStudio: () => void;
  onSettings: () => void;
}

/**
 * Passive component surface (role: component): fixed glass header with brand,
 * capsule nav, queue badge, user profile, and CTAs. Holds no business logic;
 * all data flows through props. Imports only --pt-* tokens via @shared/common
 * alias and .pt-glass/.pt-glass-card classes (AES201 row 13 compliant).
 */
export function HomepageHeader({
  brandName,
  brandIcon,
  queueCount,
  navLinks,
  user,
  isMobileMenuOpen,
  onOpenStudio,
  onSettings,
}: HomepageHeaderProps) {
  return (
    <header
      className="pt-glass pt-header"
      aria-label="Site header"
      data-mobile-menu={isMobileMenuOpen ? "open" : "closed"}
    >
      <div
        className="header-inner"
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "var(--pt-space-md)",
          padding: `0 var(--pt-space-md)`,
          height: "100%",
        }}
      >
        <div
          className="brand"
          style={{
            display: "flex",
            alignItems: "center",
            gap: "var(--pt-space-sm)",
          }}
        >
          <span
            className="brand-icon"
            aria-hidden="true"
            style={{
              fontSize: "var(--pt-text-headline-md)",
              lineHeight: 1,
            }}
          >
            {brandIcon}
          </span>
          <span
            className="brand-name"
            style={{
              fontFamily: "var(--pt-font-sans)",
              fontSize: "var(--pt-text-headline-sm)",
              fontWeight: 600,
              color: "var(--pt-on-surface)",
              letterSpacing: "-0.02em",
            }}
          >
            {brandName}
          </span>
        </div>

        <nav
          className="nav-capsule"
          aria-label="Main navigation"
          style={{
            display: "flex",
            alignItems: "center",
            gap: "var(--pt-space-xs)",
            padding: `var(--pt-space-xs) var(--pt-space-md)`,
            borderRadius: "var(--pt-radius-full)",
            border: `1px solid var(--pt-outline-variant)`,
            background: "var(--pt-surface-dim)",
          }}
        >
          {navLinks.map((link) => (
            <a
              key={link.id}
              href={link.href}
              className="nav-link"
              aria-current={link.active ? "page" : undefined}
              style={{
                padding: `var(--pt-space-xs) var(--pt-space-sm)`,
                borderRadius: "var(--pt-radius)",
                fontSize: "var(--pt-text-body-sm)",
                color: link.active
                  ? "var(--pt-primary)"
                  : "var(--pt-on-surface-variant)",
                textDecoration: "none",
              }}
              onClick={() => {
                // Anchor navigation; no business logic in passive surface.
              }}
            >
              {link.label}
            </a>
          ))}
        </nav>

        <div
          className="header-actions"
          style={{
            display: "flex",
            alignItems: "center",
            gap: "var(--pt-space-sm)",
          }}
        >
          {queueCount > 0 && (
            <span
              className="queue-badge"
              aria-label={
                queueCount === 1
                  ? "1 item in queue"
                  : `${queueCount} items in queue`
              }
              style={{
                display: "inline-flex",
                alignItems: "center",
                justifyContent: "center",
                minWidth: "var(--pt-touch-target)",
                minHeight: "var(--pt-touch-target)",
                padding: `0 var(--pt-space-sm)`,
                borderRadius: "var(--pt-radius-full)",
                background: "var(--pt-primary-container)",
                color: "var(--pt-on-primary)",
                fontSize: "var(--pt-text-label-sm)",
                fontWeight: 600,
                fontFamily: "var(--pt-font-mono)",
              }}
            >
              {queueCount}
            </span>
          )}
          {user && (
            <div
              className="user-profile"
              aria-label={user.name}
              style={{
                display: "flex",
                alignItems: "center",
                gap: "var(--pt-space-sm)",
              }}
            >
              <span
                className="user-initials"
                aria-hidden="true"
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  minWidth: "var(--pt-touch-target)",
                  minHeight: "var(--pt-touch-target)",
                  borderRadius: "var(--pt-radius-full)",
                  background: "var(--pt-surface-container)",
                  border: `1px solid var(--pt-outline-variant)`,
                  fontSize: "var(--pt-text-body-sm)",
                  fontWeight: 600,
                  color: "var(--pt-on-surface)",
                  fontFamily: "var(--pt-font-sans)",
                }}
              >
                {user.initials}
              </span>
              <div className="user-info">
                <span
                  className="user-name"
                  style={{
                    display: "block",
                    fontSize: "var(--pt-text-body-sm)",
                    fontWeight: 600,
                    color: "var(--pt-on-surface)",
                  }}
                >
                  {user.name}
                </span>
                <span
                  className="user-plan"
                  style={{
                    display: "block",
                    fontSize: "var(--pt-text-code-path)",
                    color: "var(--pt-on-surface-dim)",
                    fontFamily: "var(--pt-font-mono)",
                  }}
                >
                  {user.plan}
                </span>
              </div>
            </div>
          )}
          <button
            type="button"
            className="cta-open-studio"
            onClick={onOpenStudio}
            style={{
              padding: `var(--pt-space-xs) var(--pt-space-md)`,
              borderRadius: "var(--pt-radius-full)",
              border: `1px solid var(--pt-primary)`,
              background: "transparent",
              color: "var(--pt-primary)",
              fontSize: "var(--pt-text-body-sm)",
              fontWeight: 600,
              cursor: "pointer",
              minWidth: "var(--pt-touch-target)",
              minHeight: "var(--pt-touch-target)",
            }}
          >
            Open Studio
          </button>
          <button
            type="button"
            className="cta-settings"
            onClick={onSettings}
            style={{
              padding: `var(--pt-space-xs) var(--pt-space-md)`,
              borderRadius: "var(--pt-radius-full)",
              border: `1px solid var(--pt-outline-variant)`,
              background: "transparent",
              color: "var(--pt-on-surface-variant)",
              fontSize: "var(--pt-text-body-sm)",
              fontWeight: 600,
              cursor: "pointer",
              minWidth: "var(--pt-touch-target)",
              minHeight: "var(--pt-touch-target)",
            }}
          >
            Settings
          </button>
        </div>
      </div>
    </header>
  );
}
