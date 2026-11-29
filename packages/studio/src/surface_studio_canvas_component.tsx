import {
  useState,
  useRef,
  useEffect,
  type JSX,
  type DragEvent,
  type ChangeEvent,
} from "react";

import type { StudioFileMeta } from "./surface_studio_layer_panel_component";

const QUALITY_OPTIONS = ["Low", "Med", "High"] as const;
type QualityOption = (typeof QUALITY_OPTIONS)[number];

const RESOLUTION_OPTIONS = ["720p", "1080p"] as const;
type ResolutionOption = (typeof RESOLUTION_OPTIONS)[number];

/**
 * Return `url` only when it uses a scheme safe for an `<img src>`.
 *
 * A composite preview arrives from the backend or a local object URL, so the
 * only schemes allowed are the ones that render pixels: ``http``/``https``,
 * ``blob``, and ``data:image/*``. Anything else (``javascript:``,
 * ``data:text/html``, a bare relative path that could be hijacked) is dropped
 * so a hostile ``previewUrl`` cannot execute script through the DOM.
 *
 * Exported so the XSS guard can be unit-tested directly without rendering
 * the whole canvas (defect G1).
 */
export function sanitizePreviewUrl(url: string | undefined): string | undefined {
  if (!url) return undefined;
  const trimmed = url.trim();
  if (/^https?:\/\//i.test(trimmed)) return trimmed;
  if (/^blob:/i.test(trimmed)) return trimmed;
  if (/^data:image\//i.test(trimmed)) return trimmed;
  return undefined;
}

export interface StudioCanvasProgress {
  readonly percent: number;
  readonly stage: string;
}

/** Caption metadata for the completed render shown in the preview modal. */
export interface StudioRenderInfo {
  readonly runId: string;
  readonly filename?: string;
  readonly durationSeconds?: number;
  readonly sizeBytes?: number;
  readonly codec: string;
}

/**
 * Main canvas panel (role: component). Matches the reference UI:
 * top zoom toolbar (with upload + re-inspect actions), large center
 * preview mockup or empty-state dropzone, bottom quality/resolution/
 * preview/render controls — all inside one flex column so the bottom
 * bar never overlaps the canvas.
 *
 * The `runId` / `progress` props drive the real pipeline notification bar
 * in place of the old 1.2s fake timer. Quality / Resolution selectors are
 * cosmetic passthroughs only (no wire field).
 */
export interface StudioCanvasProps {
  className?: string;
  onRender?: (settings: { quality: string; resolution: string }) => void;
  readonly runId?: string | null;
  readonly progress?: StudioCanvasProgress | null;
  readonly onPickFile?: (file: File) => void;
  readonly onReinspect?: () => void;
  readonly hasDocument?: boolean;
  readonly fileMeta?: StudioFileMeta;
  /**
   * Optional composite preview image (object URL / data URL) for the PSD.
   * When present, the canvas renders it in place of the SVG placeholder.
   */
  readonly previewUrl?: string;
  /**
   * Object URL of the rendered MP4 for the preview modal. Distinct from
   * `previewUrl` (composite image) — this one feeds the modal `<video>`.
   */
  readonly renderPreviewUrl?: string;
  /** Set when the render output download failed; the modal shows an error placeholder. */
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

export function StudioCanvas({
  className,
  onRender,
  runId,
  progress,
  onPickFile,
  onReinspect,
  hasDocument = false,
  fileMeta,
  previewUrl: rawPreviewUrl,
  renderPreviewUrl,
  renderError,
  renderInfo,
  renderDownloading,
  onDownloadRender,
  onPreviewOpen,
}: StudioCanvasProps): JSX.Element {
  const previewUrl = sanitizePreviewUrl(rawPreviewUrl);
  const safeUrl = sanitizePreviewUrl(renderPreviewUrl);
  const [zoom, setZoom] = useState(78);
  const [quality, setQuality] = useState<QualityOption>(QUALITY_OPTIONS[2]);
  const [resolution, setResolution] = useState<ResolutionOption>("1080p");
  const [hasRendered, setHasRendered] = useState(false);
  const [isPreviewModalOpen, setIsPreviewModalOpen] = useState(false);
  const [localNotification, setLocalNotification] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // The real pipeline state (runId + progress) takes precedence over the
  // local cosmetic notification so the bar reflects the live run.
  const activeRun = runId != null && progress != null;
  const isRendering = activeRun
    ? progress.stage !== "completed" && progress.stage !== "failed"
    : false;
  const renderNotification = activeRun
    ? progress.percent >= 100 || progress.stage === "completed"
      ? `Render complete at ${progress.percent}%.`
      : `Rendering timelapse · ${progress.stage} · ${Math.round(progress.percent)}%`
    : localNotification;

  const handleZoomOut = () => setZoom((z) => Math.max(25, z - 10));
  const handleZoomIn = () => setZoom((z) => Math.min(200, z + 10));
  const handleZoomFit = () => setZoom(78);
  const handleZoomActual = () => setZoom(100);

  // Delegate file pick / drag-drop to the container through onPickFile.
  // The canvas component stays passive (AES201 / AES406).
  //
  // Drag-flicker guard: DragEvent.relatedTarget is null in browsers, so we
  // use a counter incremented on onDragEnter and decremented on onDragLeave.
  // Only clear isDragging when the counter reaches zero (pointer left the
  // stage subtree entirely).
  const dragCounterRef = useRef(0);

  const handleDragEnter = () => {
    dragCounterRef.current += 1;
    setIsDragging(true);
  };

  const handleDragLeave = () => {
    dragCounterRef.current = Math.max(0, dragCounterRef.current - 1);
    if (dragCounterRef.current === 0) {
      setIsDragging(false);
    }
  };

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    dragCounterRef.current = 0;
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      const file = e.dataTransfer.files[0];
      if (file && (file.type.startsWith("image/") || file.name.toLowerCase().endsWith(".psd"))) {
        onPickFile?.(file);
      }
    }
  };

  const handleFileInputChange = (e: ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      onPickFile?.(e.target.files[0]);
    }
    // Clear the input value so selecting the same file path consecutively
    // triggers onChange.
    e.target.value = "";
  };

  const handleRenderClick = () => {
    if (activeRun && isRendering) return;
    if (onRender) {
      onRender({ quality, resolution });
    }
    // When no live pipeline state is wired, surface a transient local
    // notification so the control feels responsive.
    if (!activeRun) {
      setLocalNotification(
        `Render request queued at ${resolution} (${quality} quality)...`,
      );
      setTimeout(() => setLocalNotification(null), 2500);
    }
    setHasRendered(false);
  };

  const handlePreviewClick = () => {
    if (activeRun && isRendering) {
      setLocalNotification("Rendering in progress... please wait.");
      setTimeout(() => setLocalNotification(null), 3000);
      return;
    }
    if (!safeUrl && !renderError) {
      setLocalNotification("No render output yet. Click RENDER first to generate video.");
      setTimeout(() => setLocalNotification(null), 4000);
      return;
    }
    onPreviewOpen?.();
    setIsPreviewModalOpen(true);
  };

  const closePreviewModal = () => {
    setIsPreviewModalOpen(false);
    if (renderPreviewUrl) {
      URL.revokeObjectURL(renderPreviewUrl);
    }
  };

  // Revoke the render object URL on unmount (and whenever it is replaced,
  // which also discards a stale preview before a new one is shown).
  useEffect(() => {
    return () => {
      if (renderPreviewUrl) {
        URL.revokeObjectURL(renderPreviewUrl);
      }
    };
  }, [renderPreviewUrl]);

  // Mark the local "rendered" flag when the live pipeline reports completion.
  useEffect(() => {
    if (activeRun && (progress.percent >= 100 || progress.stage === "completed")) {
      setHasRendered(true);
    }
  }, [activeRun, progress]);

  useEffect(() => {
    if (!isPreviewModalOpen) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        closePreviewModal();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isPreviewModalOpen, renderPreviewUrl]);

  return (
    <section
      className={className ?? "pt-studio-canvas"}
      aria-label="Studio canvas"
      data-testid="studio-canvas"
    >
      <input
        type="file"
        ref={fileInputRef}
        style={{ display: "none" }}
        accept=".psd,image/*"
        onChange={handleFileInputChange}
        aria-hidden="true"
        data-testid="studio-canvas-file-input"
      />

      <div className="pt-studio-canvas-header">
        <div className="pt-studio-canvas-toolbar">
          <button
            type="button"
            className="pt-studio-canvas-btn"
            onClick={handleZoomOut}
            aria-label="Zoom out"
            title="Zoom out"
          >
            −
          </button>
          <button
            type="button"
            className="pt-studio-canvas-btn"
            onClick={handleZoomIn}
            aria-label="Zoom in"
            title="Zoom in"
          >
            +
          </button>
          <button
            type="button"
            className="pt-studio-canvas-btn"
            onClick={handleZoomFit}
            aria-label="Fit to canvas"
            title="Fit to canvas"
          >
            Fit
          </button>
          <button
            type="button"
            className="pt-studio-canvas-btn"
            onClick={handleZoomActual}
            aria-label={`Actual size (${zoom}%)`}
            title={`Actual size (${zoom}%)`}
          >
            {zoom}%
          </button>
          <span className="pt-studio-canvas-toolbar-spacer" aria-hidden="true" />
          {hasDocument ? (
            <>
              <button
                type="button"
                className="pt-studio-canvas-btn pt-studio-canvas-upload-btn"
                onClick={() => fileInputRef.current?.click()}
                aria-label="Replace PSD document"
                title="Replace PSD document"
                data-testid="studio-upload-btn"
              >
                <span className="material-symbols-outlined">
                  upload
                </span>
                Replace
              </button>
              <button
                type="button"
                className="pt-studio-canvas-btn"
                onClick={onReinspect}
                aria-label="Re-inspect PSD document"
                title="Re-inspect PSD document"
                data-testid="studio-reinspect-btn"
              >
                ↻
              </button>
            </>
          ) : null}
        </div>
      </div>

      <div
        className="pt-studio-canvas-stage"
        data-testid="studio-canvas-stage"
        onDragEnter={handleDragEnter}
        onDragOver={(e) => {
          e.preventDefault();
        }}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
      >
        {hasDocument ? (
          <>
            <div
              className="pt-studio-canvas-frame"
              style={{
                transform: `scale(${zoom / 100})`,
                transformOrigin: "center center",
                transition: "transform 0.15s ease-out",
              }}
            >
              <div className="pt-studio-canvas-preview">
                {previewUrl ? (
                  <img
                    src={previewUrl}
                    alt="PSD composite"
                    title={fileMeta?.name ?? "PSD document"}
                    style={{ width: "100%", height: "100%", objectFit: "contain", display: "block" }}
                    data-testid="studio-canvas-preview-img"
                  />
                ) : (
                  <>
                    <svg
                      width="64"
                      height="64"
                      viewBox="0 0 24 24"
                      fill="none"
                      aria-hidden="true"
                      className="pt-studio-canvas-icon"
                    >
                      <rect
                        x="3"
                        y="3"
                        width="18"
                        height="18"
                        rx="3"
                        stroke="currentColor"
                        strokeWidth="1.2"
                      />
                      <circle cx="8.5" cy="8.5" r="1.75" fill="currentColor" />
                      <path
                        d="m3 17 5-5 4 4 3-3 6 6"
                        stroke="currentColor"
                        strokeWidth="1.2"
                        strokeLinejoin="round"
                        fill="none"
                      />
                    </svg>
                    <span className="pt-studio-canvas-label">img</span>
                  </>
                )}
              </div>
              <span
                className="pt-studio-canvas-chip"
                title={fileMeta?.name}
                data-testid="studio-canvas-chip"
              >
                {fileMeta?.name
                  ? `${fileMeta.name}${fileMeta.dimensions ? ` · ${fileMeta.dimensions} PX` : ""}`
                  : "CANVAS PREVIEW · 3000 × 3000 PX"}
              </span>
            </div>
            {isDragging ? (
              <div className="pt-studio-canvas-drag-overlay">
                <span>Drop new .PSD to replace</span>
              </div>
            ) : null}
          </>
        ) : (
          <div
            className={`pt-studio-canvas-dropzone${isDragging ? " pt-studio-canvas-dropzone-drag" : ""}`}
            onClick={() => fileInputRef.current?.click()}
            role="button"
            tabIndex={0}
            aria-label="Drop PSD file or click to browse"
            data-testid="studio-canvas-empty-dropzone"
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                fileInputRef.current?.click();
              }
            }}
          >
            <span className="material-symbols-outlined pt-studio-canvas-dropzone-icon">
              cloud_upload
            </span>
            <span className="pt-studio-canvas-dropzone-label">
              {isDragging ? "Drop PSD file to inspect" : "Click or drag new .PSD to replace"}
            </span>
            <span className="pt-studio-canvas-dropzone-hint">
              Photoshop CC 2024+ · Max 500 MB
            </span>
          </div>
        )}

        {renderNotification ? (
          <div
            style={{
              position: "absolute",
              top: "1rem",
              right: "1rem",
              background: "rgba(16, 24, 38, 0.9)",
              border: "1px solid var(--pt-outline-variant, rgba(255, 255, 255, 0.15))",
              backdropFilter: "blur(12px)",
              color: "#ffffff",
              padding: "0.5rem 1rem",
              borderRadius: "var(--pt-radius-md, 8px)",
              fontSize: "12px",
              fontFamily: "var(--pt-font-mono, monospace)",
              boxShadow: "0 8px 24px rgba(0, 0, 0, 0.4)",
              zIndex: 10,
              display: "flex",
              alignItems: "center",
              gap: "8px",
              minWidth: "260px",
            }}
            role="status"
            aria-live="polite"
          >
            <span
              className="material-symbols-outlined"
              style={{ fontSize: "16px", color: "#e2e6ee" }}
            >
              {isRendering ? "hourglass_top" : "check_circle"}
            </span>
            <span style={{ flex: 1 }}>{renderNotification}</span>
            {activeRun ? (
              <div
                style={{
                  width: "120px",
                  height: "6px",
                  borderRadius: "3px",
                  background: "rgba(255, 255, 255, 0.12)",
                  overflow: "hidden",
                }}
                role="progressbar"
                aria-label="Render progress"
                aria-valuenow={Math.round(Math.max(0, Math.min(100, progress.percent)))}
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuetext={`${Math.round(progress.percent)}%: ${progress.stage}`}
              >
                <div
                  style={{
                    width: `${Math.max(0, Math.min(100, progress.percent))}%`,
                    height: "100%",
                    background: isRendering ? "#e2e6ee" : "#10b981",
                    transition: "width 0.25s ease",
                  }}
                />
              </div>
            ) : null}
          </div>
        ) : null}
      </div>

      <footer className="pt-studio-bottom-bar">
        <div className="pt-studio-bottom-bar-inner">
          <div className="pt-studio-bottom-section">
            <div className="pt-studio-quality-slider">
              <span className="pt-studio-quality-slider-label">QUALITY</span>
              <div
                className="pt-studio-quality-slider-options"
                style={{ gridTemplateColumns: `repeat(3, 1fr)` }}
              >
                <span
                  className="pt-studio-quality-slider-thumb"
                  style={{ transform: `translateX(${QUALITY_OPTIONS.indexOf(quality) * 100}%)` }}
                  aria-hidden="true"
                />
                {QUALITY_OPTIONS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    className={`pt-studio-quality-option${quality === q ? " pt-studio-quality-option-active" : ""}`}
                    onClick={() => setQuality(q)}
                    aria-pressed={quality === q}
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          </div>

          <div className="pt-studio-bottom-section">
            <div className="pt-studio-resolution-slider">
              <span className="pt-studio-resolution-slider-label">RESOLUTION</span>
              <div
                className="pt-studio-resolution-slider-options"
                style={{ gridTemplateColumns: `repeat(2, 1fr)` }}
              >
                <span
                  className="pt-studio-resolution-slider-thumb"
                  style={{ transform: `translateX(${RESOLUTION_OPTIONS.indexOf(resolution) * 100}%)` }}
                  aria-hidden="true"
                />
                {RESOLUTION_OPTIONS.map((res) => (
                  <button
                    key={res}
                    type="button"
                    className={`pt-studio-resolution-option${resolution === res ? " pt-studio-resolution-option-active" : ""}`}
                    onClick={() => setResolution(res)}
                    aria-pressed={resolution === res}
                  >
                    {res}
                  </button>
                ))}
              </div>
            </div>
          </div>

          <div className="pt-studio-bottom-actions">
            <button
              type="button"
              className="pt-studio-bottom-preview"
              onClick={handlePreviewClick}
              aria-label="Preview rendered result"
              title="Preview rendered result"
              style={{
                borderColor: hasRendered ? "rgba(255, 255, 255, 0.35)" : undefined,
                color: hasRendered ? "#ffffff" : "#e2e6ee",
              }}
            >
              <span
                className="material-symbols-outlined"
                style={{
                  fontSize: "18px",
                  color: hasRendered ? "#ffffff" : "#8b919d",
                }}
              >
                visibility
              </span>
              Preview
            </button>

            <button
              type="button"
              className={`pt-studio-bottom-render${
                !hasDocument ? " pt-studio-bottom-render--empty" : ""
              }`}
              onClick={handleRenderClick}
              disabled={isRendering}
              aria-busy={isRendering}
            >
              <span className="material-symbols-outlined">
                {isRendering ? "hourglass_empty" : "play_arrow"}
              </span>
              {isRendering ? "RENDERING..." : "RENDER"}
            </button>
          </div>
        </div>
      </footer>

      {isPreviewModalOpen ? (
        <div
          role="dialog"
          aria-label="Render output preview"
          style={{
            position: "fixed",
            inset: 0,
            zIndex: 100,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            background: "rgba(7, 10, 14, 0.85)",
            backdropFilter: "blur(8px)",
            padding: "1rem",
          }}
          onClick={closePreviewModal}
        >
          <div
            style={{
              background: "#0c1017",
              border: "1px solid rgba(255, 255, 255, 0.15)",
              borderRadius: "12px",
              maxWidth: "680px",
              width: "100%",
              overflow: "hidden",
              boxShadow: "0 20px 40px rgba(0,0,0,0.6)",
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <div
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                padding: "1rem 1.25rem",
                borderBottom: "1px solid rgba(255, 255, 255, 0.08)",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                <span className="material-symbols-outlined" style={{ color: "#10b981", fontSize: "20px" }}>
                  check_circle
                </span>
                <span style={{ fontWeight: 600, color: "#fff", fontSize: "14px" }}>
                  Render Output Preview
                </span>
                <span
                  style={{
                    fontSize: "11px",
                    padding: "2px 8px",
                    borderRadius: "4px",
                    background: "rgba(255, 255, 255, 0.08)",
                    color: "#e2e6ee",
                    border: "1px solid rgba(255, 255, 255, 0.2)",
                    fontFamily: "var(--pt-font-mono, monospace)",
                  }}
                >
                  {resolution} • 60 FPS • {quality}
                </span>
              </div>
              <button
                type="button"
                onClick={closePreviewModal}
                style={{
                  background: "none",
                  border: "none",
                  color: "#8b919d",
                  cursor: "pointer",
                  fontSize: "18px",
                }}
                aria-label="Close preview modal"
              >
                ✕
              </button>
            </div>

            <div
              style={{
                position: "relative",
                background: "#05070a",
                aspectRatio: "16/9",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
              }}
            >
              {safeUrl ? (
                <video
                  src={safeUrl}
                  autoPlay
                  controls
                  data-testid="studio-render-video"
                  style={{ width: "100%", height: "100%", objectFit: "contain" }}
                />
              ) : renderError ? (
                <div
                  data-testid="studio-render-error"
                  style={{
                    display: "flex",
                    flexDirection: "column",
                    alignItems: "center",
                    gap: "8px",
                    color: "#8b919d",
                    fontSize: "13px",
                  }}
                >
                  <span className="material-symbols-outlined" style={{ fontSize: "40px", color: "#ef4444" }}>
                    error
                  </span>
                  {renderError}
                  {onDownloadRender ? (
                    <button
                      type="button"
                      data-testid="studio-render-retry"
                      onClick={onDownloadRender}
                      style={{
                        padding: "0.4rem 0.85rem",
                        borderRadius: "6px",
                        border: "1px solid rgba(255, 255, 255, 0.15)",
                        background: "rgba(255, 255, 255, 0.05)",
                        color: "#fff",
                        fontSize: "12px",
                        cursor: "pointer",
                      }}
                    >
                      Retry
                    </button>
                  ) : null}
                </div>
              ) : (
                <div
                  data-testid="studio-render-loading"
                  style={{
                    display: "flex",
                    flexDirection: "column",
                    alignItems: "center",
                    gap: "8px",
                    color: "#8b919d",
                    fontSize: "13px",
                  }}
                >
                  <span
                    className="material-symbols-outlined"
                    style={{ fontSize: "40px", animation: "spin 1s linear infinite" }}
                  >
                    progress_activity
                  </span>
                  Preparing preview…
                </div>
              )}
            </div>

            <div
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                padding: "0.875rem 1.25rem",
                background: "#080b10",
              }}
            >
              <div
                data-testid="studio-render-caption"
                style={{
                  fontSize: "12px",
                  color: "#8b919d",
                  fontFamily: "var(--pt-font-mono, monospace)",
                }}
              >
                {renderInfo
                  ? `${renderInfo.filename ?? `render-${renderInfo.runId}.mp4`} · ${
                      renderInfo.durationSeconds != null && renderInfo.durationSeconds > 0
                        ? `${Math.floor(renderInfo.durationSeconds / 60)}:${String(
                            Math.round(renderInfo.durationSeconds % 60),
                          ).padStart(2, "0")}`
                        : "—"
                    } · ${
                      renderInfo.sizeBytes != null && renderInfo.sizeBytes > 0
                        ? `${(renderInfo.sizeBytes / (1024 * 1024)).toFixed(1)} MB`
                        : "—"
                    } · ${renderInfo.codec}`
                  : "—"}
              </div>
              <div style={{ display: "flex", gap: "0.5rem" }}>
                <button
                  type="button"
                  data-testid="studio-render-download"
                  disabled={!safeUrl || renderDownloading}
                  onClick={onDownloadRender}
                  style={{
                    display: "inline-flex",
                    alignItems: "center",
                    gap: "4px",
                    padding: "0.4rem 0.85rem",
                    borderRadius: "6px",
                    border: "1px solid rgba(255, 255, 255, 0.15)",
                    background: "rgba(255, 255, 255, 0.05)",
                    color: "#fff",
                    fontSize: "12px",
                    cursor: safeUrl && !renderDownloading ? "pointer" : "not-allowed",
                    opacity: safeUrl && !renderDownloading ? 1 : 0.5,
                  }}
                >
                  <span className="material-symbols-outlined" style={{ fontSize: "14px" }}>
                    download
                  </span>
                  Download MP4
                </button>
                <button
                  type="button"
                  onClick={closePreviewModal}
                  style={{
                    padding: "0.4rem 0.85rem",
                    borderRadius: "6px",
                    border: "none",
                    background: "#ffffff",
                    color: "#000000",
                    fontSize: "12px",
                    fontWeight: 500,
                    cursor: "pointer",
                  }}
                >
                  Done
                </button>
              </div>
            </div>
          </div>
        </div>
      ) : null}
    </section>
  );
}
