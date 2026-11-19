/**
 * Unified compact surface (role: surface(component)). Composes Studio, Queue,
 * and Gallery into a single no-scroll viewport page.
 *
 * Layout (CSS grid, 100vh fixed):
 *   - Studio cell (left):  StudioCanvas + bottom render bar
 *   - Layers cell (mid):   StudioLayerPanel (layers list)
 *   - Queue cell (right):  Active + Queued + Completed sections
 *   - Gallery strip (bot): horizontal scroll of recent renders
 *
 * All data flows through props — passive surface (AES406).
 */

import { createElement } from "react";
import type { JSX } from "react";

import { StudioCanvas } from "../../studio/src/surface_studio_canvas_component";
import { StudioLayerPanel } from "../../studio/src/surface_studio_layer_panel_component";
import type { StudioLayerRow, StudioFileMeta } from "../../studio/src/surface_studio_layer_panel_component";
import { QueueSurface } from "../../queue/src/surface_queue_component";
import type { RunHandle, ProgressSnapshot, QueuedItem, CompletedItem } from "../../queue/src/surface_queue_component";
import { GallerySurface } from "../../gallery/src/surface_gallery_component";
import type { GalleryFeatured, GalleryItem } from "../../gallery/src/surface_gallery_component";

export interface UnifiedStudioProgress {
  readonly percent: number;
  readonly stage: string;
}

export interface UnifiedSurfaceProps {
  className?: string;
  dataQa?: string;
  ariaLabel?: string;

  // Studio props
  readonly onPickFile?: (file: File) => void;
  readonly onSelectLayer?: (layerId: string) => void;
  readonly onReinspect?: () => void;
  readonly onRender?: (settings: { quality: string; resolution: string }) => void;
  readonly layers?: readonly StudioLayerRow[];
  readonly fileMeta?: StudioFileMeta;
  readonly runId?: string | null;
  readonly progress?: UnifiedStudioProgress | null;

  // Queue props
  readonly active?: { run: RunHandle | null; progress: ProgressSnapshot | null };
  readonly queued?: readonly QueuedItem[];
  readonly completed?: readonly CompletedItem[];
  readonly onPause?: (runId: string) => void;
  readonly onCancel?: (runId: string) => void;
  readonly onDownload?: (itemId: string) => void;
  readonly activeImageSrc?: string;

  // Gallery props
  readonly featured?: GalleryFeatured | null;
  readonly recent?: readonly GalleryItem[];
  readonly completedCount?: number;
  readonly onPlay?: (id: string) => void;
  readonly onGalleryDownload?: (id: string) => void;
  readonly onRefresh?: () => void;
  readonly onClose?: () => void;
  readonly loading?: boolean;
}

export function UnifiedSurface(props: UnifiedSurfaceProps): JSX.Element {
  const {
    className,
    dataQa,
    ariaLabel,
    onPickFile,
    onSelectLayer,
    onReinspect,
    onRender,
    layers,
    fileMeta,
    runId,
    progress,
    active,
    queued,
    completed,
    onPause,
    onCancel,
    onDownload,
    activeImageSrc,
    featured,
    recent,
    completedCount,
    onPlay,
    onGalleryDownload,
    onRefresh,
    onClose,
    loading,
  } = props;

  const safeFeatured = featured ?? null;

  return createElement(
    "div",
    {
      className: className ?? "pt-unified",
      "data-qa": dataQa,
      "role": "main",
      "aria-label": ariaLabel ?? "Unified Studio Queue Gallery",
      "data-testid": "unified-surface",
    },
    // Studio cell (left): canvas + bottom bar
    createElement(
      "div",
      { className: "pt-unified-studio-cell", "data-testid": "unified-studio" },
      createElement(StudioCanvas, {
        onRender,
        runId,
        progress,
        onPickFile,
        onReinspect,
        hasDocument: Boolean(fileMeta),
        fileMeta,
      }),
    ),
    // Layers cell (middle): layers sidebar
    createElement(
      "div",
      { className: "pt-unified-layers-cell", "data-testid": "unified-layers" },
      createElement(StudioLayerPanel, {
        layers,
        onSelectLayer,
      }),
    ),
    // Queue cell (right): active + queued + completed
    createElement(
      "div",
      { className: "pt-unified-queue-cell", "data-testid": "unified-queue" },
      createElement(QueueSurface, {
        active: active ?? { run: null, progress: null },
        queued: queued ?? [],
        completed: completed ?? [],
        onPause: onPause ?? (() => undefined),
        onCancel: onCancel ?? (() => undefined),
        onDownload,
        activeImageSrc,
      }),
    ),
    // Gallery strip (bottom): horizontal scroll of recent renders
    createElement(
      "div",
      { className: "pt-unified-gallery-strip", "data-testid": "unified-gallery" },
      createElement(GallerySurface, {
        featured: safeFeatured,
        recent: recent ?? [],
        completedCount: completedCount ?? 0,
        loading,
        onPlay: onPlay ?? (() => undefined),
        onDownload: onGalleryDownload ?? (() => undefined),
        onRefresh: onRefresh ?? (() => undefined),
        onClose,
      }),
    ),
  );
}