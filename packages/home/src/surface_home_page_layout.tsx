import type { ReactNode } from "react";

export interface HomePageLayoutProps {
  header: ReactNode;
  hero?: ReactNode;
  features?: ReactNode;
  showcase?: ReactNode;
  workflow?: ReactNode;
  cta?: ReactNode;
  footer?: ReactNode;
  /** Optional overlay rendered in place of hero/features/showcase/workflow/cta
   * (e.g. the login surface when the login prompt is open). */
  children?: ReactNode;
}

/**
 * Passive layout surface (role: layout): composes all home sections in
 * document order (Hero → Workflow → Architecture/Features → Showcase → CTA → Footer) inside
 * a <main> wrapper. Receives each rendered section as a React.ReactNode slot;
 * imports NO section surface — only --pt-* tokens via @shared/common and
 * taxonomy VOs where needed (AES201 row 13 compliant, AES406 passive).
 */
export function HomePageLayout({
  header,
  hero,
  features,
  showcase,
  workflow,
  cta,
  footer,
  children,
}: HomePageLayoutProps) {
  return (
    <main className="pt-shell pt-main pt-homepage">
      {header}
      {children !== undefined ? (
        children
      ) : (
        <>
          {hero}
          {workflow}
          {features}
          {showcase}
          {cta}
        </>
      )}
      {footer}
    </main>
  );
}
