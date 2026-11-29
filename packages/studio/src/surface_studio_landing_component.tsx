import type { JSX } from "react";

import {
  StudioCanvas,
  type StudioRenderInfo,
} from "./surface_studio_canvas_component";
import {
  StudioLayerPanel,
  type StudioLayerRow,
  type StudioFileMeta,
} from "./surface_studio_layer_panel_component";

/**
 * Root passive surface component (role: surface(component)). Composes the
 * studio editor screen matching the reference UI: left main canvas panel
 * (canvas + bottom bar) and the right source PSD + layers sidebar.
 * All data flows through props — passive, no business logic.
 */

export interface StudioLandingProgress {
  readonly percent: number;
  readonly stage: string;
}

export interface StudioLandingProps {
  className?: string;
  dataQa?: string;
  readonly onPickFile?: (file: File) => void;
  readonly onSelectLayer?: (layerId: string) => void;
  readonly onRemoveLayer?: (layerId: string) => void;
  readonly onRearrangeLayers?: (fromIndex: number, toIndex: number) => void;
  readonly onToggleVisibility?: (layerId: string, visible: boolean) => void;
  readonly onReinspect?: () => void;
  readonly onRender?: (settings: { quality: string; resolution: string }) => void;
  readonly layers?: readonly StudioLayerRow[];
  readonly activeLayerId?: string;
  readonly fileMeta?: StudioFileMeta;
  readonly runId?: string | null;
  readonly progress?: StudioLandingProgress | null;
  /**
   * Live inspect status. Only when "ready" with a real previewUrl does
   * the canvas render document content (fileMeta alone is just header
   * text, not proof a PSD was loaded).
   */
  readonly status?: string;
  /**
   * Optional composite preview image URL for the PSD document.
   */
  readonly previewUrl?: string;
  /**
   * Object URL of the rendered MP4, set once a run completes and its
   * output downloads successfully. Distinct from `previewUrl` (composite
   * image) — this one feeds the preview modal's `<video>`.
   */
  readonly renderPreviewUrl?: string;
  /** Set when the render output could not be downloaded; the modal shows an error placeholder. */
  readonly renderError?: string | null;
  /** Caption metadata for the completed render (run id, duration, size, codec). */
  readonly renderInfo?: StudioRenderInfo | null;
  /** True while the fallback aggregate download is in flight; disables the download button. */
  readonly renderDownloading?: boolean;
  /** Trigger a real browser download of the rendered MP4. */
  readonly onDownloadRender?: () => void;
  /** Invoked when the preview modal opens so a fresh object URL can be minted. */
  readonly onPreviewOpen?: () => void;
}

// Re-export the shared surface types so the composition root can type the
// studio props it passes in without reaching into the panel module directly.
export type {
  StudioLayerRow,
  StudioFileMeta,
} from "./surface_studio_layer_panel_component";

export function StudioLanding({
  className,
  dataQa,
  onPickFile,
  onSelectLayer,
  onRemoveLayer,
  onRearrangeLayers,
  onToggleVisibility,
  onReinspect,
  onRender,
  layers,
  activeLayerId,
  fileMeta,
  runId,
  progress,
  status,
  previewUrl,
  renderPreviewUrl,
  renderError,
  renderInfo,
  renderDownloading,
  onDownloadRender,
  onPreviewOpen,
}: StudioLandingProps): JSX.Element {
  return (
    <div
      className={`pt-shell pt-studio${className ? ` ${className}` : ""}`}
      data-qa={dataQa}
      data-testid="studio-landing"
    >
      <span className="pt-studio-orb pt-studio-orb-a" aria-hidden="true" />
      <span className="pt-studio-orb pt-studio-orb-b" aria-hidden="true" />
      <span className="pt-studio-orb pt-studio-orb-c" aria-hidden="true" />
      <div className="pt-studio-body">
        <main className="pt-studio-main">
          <StudioCanvas
            onRender={onRender}
            runId={runId}
            progress={progress}
            onPickFile={onPickFile}
            onReinspect={onReinspect}
            // Show document content only when an inspect actually completed
            // (status "ready") AND a composite preview exists to render.
            // `previewUrl` is currently only ever undefined client-side:
            // the real preview image lands with the backend preview
            // endpoint (a follow-up), which will feed it here as a prop.
            // Until then this gate intentionally renders the empty
            // dropzone, and the gate logic is unit-tested directly by
            // passing previewUrl as a prop (defect G2).
            hasDocument={status === "ready" && Boolean(previewUrl)}
            previewUrl={previewUrl}
            renderPreviewUrl={renderPreviewUrl}
            renderError={renderError}
            renderInfo={renderInfo}
            renderDownloading={renderDownloading}
            onDownloadRender={onDownloadRender}
            onPreviewOpen={onPreviewOpen}
            fileMeta={fileMeta}
          />
        </main>
        <aside className="pt-studio-sidebar">
          <StudioLayerPanel
            layers={layers}
            activeLayerId={activeLayerId}
            onSelectLayer={onSelectLayer}
            onRemoveLayer={onRemoveLayer}
            onRearrangeLayers={onRearrangeLayers}
            onToggleVisibility={onToggleVisibility}
          />
        </aside>
      </div>
    </div>
  );
}
