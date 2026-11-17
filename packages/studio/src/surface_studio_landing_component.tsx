import type { JSX } from "react";

import { StudioCanvas } from "./studio_studio_canvas";
import { StudioLayerPanel } from "./studio_studio_layer_panel";
import { StudioBottomBar } from "./studio_studio_bottom_bar";

/**
 * Root passive surface component (role: surface(component)). Composes the
 * studio editor screen matching the reference UI: shared header (from header/),
 * left main canvas panel, right source PSD + layers sidebar, and bottom controls.
 * All data flows through props — passive, no business logic.
 */
export interface StudioLandingProps {
  className?: string;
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
      <div className="pt-studio-body">
        <main className="pt-studio-main">
          <StudioCanvas />
          <StudioBottomBar />
        </main>
        <aside className="pt-studio-sidebar">
          <StudioLayerPanel />
        </aside>
      </div>
    </div>
  );
}