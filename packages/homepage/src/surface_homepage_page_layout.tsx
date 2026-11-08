import type { ReactNode } from "react";

export interface HomepagePageLayoutProps {
  header: ReactNode;
  hero: ReactNode;
  features: ReactNode;
  showcase: ReactNode;
  workflow: ReactNode;
  cta: ReactNode;
  footer: ReactNode;
}

/**
 * Passive layout surface (role: layout): composes all homepage sections in
 * document order (Hero → Features → Showcase → Workflow → CTA → Footer) inside
 * a <main> wrapper. Receives each rendered section as a React.ReactNode slot;
 * imports NO section surface — only --pt-* tokens via @shared/common and
 * taxonomy VOs where needed (AES201 row 13 compliant, AES406 passive).
 */
export function HomepagePageLayout({
  header,
  hero,
  features,
  showcase,
  workflow,
  cta,
  footer,
}: HomepagePageLayoutProps) {
  return (
    <main className="pt-shell pt-main pt-homepage">
      {header}
      {hero}
      {features}
      {showcase}
      {workflow}
      {cta}
      {footer}
    </main>
  );
}
