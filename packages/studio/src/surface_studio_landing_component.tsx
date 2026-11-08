import type { JSX } from "react";

import { CTABanner } from "./surface_studio_cta_component";
import {
  StudioCanvasMockup,
} from "./surface_studio_canvas_component";
import { FeatureGrid } from "./surface_studio_features_component";
import { StudioFooter } from "./surface_studio_footer_component";
import { StudioHeader } from "./surface_studio_header_component";
import { StudioHero } from "./surface_studio_hero_component";
import { ShowcaseReel } from "./surface_studio_showcase_component";
import {
  WorkflowSteps,
} from "./surface_studio_workflow_component";

/**
 * Root passive surface component (role: surface(component)). Composes the
 * studio landing page: fixed header, hero, studio canvas mockup, feature
 * grid, showcase reel, workflow steps, CTA banner, and footer.
 *
 * AES406: passive surface — no business logic, no API calls, no state
 * management, no Contract/Agent/Capabilities/Utility imports.
 *
 * AES101: `surface_studio_landing_component` (lowercase, ≥3 words).
 * AES102: suffix `component` (allowed for surface layer).
 * AES705: file lives under packages/studio/src/, not the member root.
 */
export interface StudioLandingProps {
  className?: string;
  /** Optional analytics/route label emitted by the composition root. */
  dataQa?: string;
}

export function StudioLanding({
  className,
  dataQa,
}: StudioLandingProps): JSX.Element {
  return (
    <div
      className={`pt-shell${className ? ` ${className}` : ""}`}
      data-qa={dataQa}
      data-testid="studio-landing"
    >
      <StudioHeader />

      <main className="pt-main">
        <StudioHero />
        <StudioCanvasMockup />
        <FeatureGrid />
        <ShowcaseReel />
        <WorkflowSteps />
        <CTABanner />
      </main>

      <StudioFooter />
    </div>
  );
}
