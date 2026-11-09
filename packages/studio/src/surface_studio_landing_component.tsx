import type { JSX } from "react";

import { StudioCanvasMockup } from "./surface_studio_canvas_component";
import { StudioFooter } from "./surface_studio_footer_component";
import { StudioHeader } from "./surface_studio_header_component";

/**
 * Root passive surface component (role: surface(component)). Composes the
 * studio editor screen: fixed header, canvas stage with live render and
 * layer inspector, timeline scrub control, and footer.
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
      className={`pt-shell pt-studio${className ? ` ${className}` : ""}`}
      data-qa={dataQa}
      data-testid="studio-landing"
    >
      <StudioHeader />

      <main className="pt-main">
        <StudioCanvasMockup />
      </main>

      <StudioFooter />
    </div>
  );
}
