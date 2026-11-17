import type { JSX } from "react";

import { StudioCanvas } from "./surface_studio_canvas_component";
import { StudioLayerPanel } from "./surface_studio_layer_panel_component";

/**
 * Root passive surface component (role: surface(component)). Composes the
 * studio editor screen matching the reference UI: shared header (from header-menu/),
 * left main canvas panel (canvas + bottom bar), right source PSD + layers sidebar.
 * All data flows through props — passive, no business logic.
 */
export interface StudioLandingProps {
  className?: string;
  dataQa?: string;
  onRender?: (settings: { quality: string; resolution: string }) => void;
}

export function StudioLanding({
  className,
  dataQa,
  onRender,
}: StudioLandingProps): JSX.Element {
  return (
    <div
      className={`pt-shell pt-studio${className ? ` ${className}` : ""}`}
      data-qa={dataQa}
      data-testid="studio-landing"
    >
      <div className="pt-studio-body">
        <main className="pt-studio-main">
          <StudioCanvas onRender={onRender} />
        </main>
        <aside className="pt-studio-sidebar">
          <StudioLayerPanel />
        </aside>
      </div>
    </div>
  );
}
