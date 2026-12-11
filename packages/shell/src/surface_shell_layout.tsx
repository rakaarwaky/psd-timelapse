import type { ReactNode } from "react";

export interface ShellLayoutProps {
  /** Header slot — receives HeaderMenu from header/. */
  readonly header: ReactNode;
  /** Optional hero slot — receives HeaderMenuHero from header/. */
  readonly hero?: ReactNode;
  /** Main content slot — the page surface (queue, gallery, studio). */
  readonly children?: ReactNode;
  /** Footer slot — receives Footer from footer/. */
  readonly footer: ReactNode;
  /** Optional extra className for the shell wrapper. */
  readonly className?: string;
}

/**
 * Passive layout surface (role: layout, AES406): composes the shared
 * application shell — header, optional hero, main content, footer — inside
 * one wrapper. Receives each rendered section as a ReactNode slot; imports
 * no section surface (AES201 row 13 compliant, AES406 passive).
 *
 * The .pt-app-page class activates the dark glassmorphism body reset in
 * shared/src/common/styles.css (lines 2238–2254). The .pt-shell class
 * applies the dark surface background and font stack (lines 402–406).
 */
export function ShellLayout({
  header,
  hero,
  children,
  footer,
  className,
}: ShellLayoutProps) {
  const shellClass = className
    ? `pt-shell pt-app-page ${className}`
    : "pt-shell pt-app-page";

  return (
    <div className={shellClass}>
      {header}
      {hero}
      {children}
      {footer}
    </div>
  );
}
