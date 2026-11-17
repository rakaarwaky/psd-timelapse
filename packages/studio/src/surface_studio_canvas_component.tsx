import { useState, type JSX } from "react";

/**
 * Main canvas panel (role: component). Matches the reference UI:
 * top zoom toolbar, large center preview mockup with live label,
 * bottom quality/resolution/preview/render controls — all inside one
 * flex column so the bottom bar never overlaps the canvas.
 */
export interface StudioCanvasProps {
  className?: string;
  onRender?: (settings: { quality: string; resolution: string }) => void;
}

export function StudioCanvas({
  className,
  onRender,
}: StudioCanvasProps): JSX.Element {
  const [zoom, setZoom] = useState(78);
  const [quality, setQuality] = useState<"Low" | "Med" | "High">("High");
  const [resolution, setResolution] = useState<"720p" | "1080p">("1080p");
  const [isPreviewLive, setIsPreviewLive] = useState(true);
  const [isRendering, setIsRendering] = useState(false);
  const [renderNotification, setRenderNotification] = useState<string | null>(null);

  const handleZoomOut = () => setZoom((z) => Math.max(25, z - 10));
  const handleZoomIn = () => setZoom((z) => Math.min(200, z + 10));
  const handleZoomFit = () => setZoom(78);
  const handleZoomActual = () => setZoom(100);

  const handleRenderClick = () => {
    if (isRendering) return;
    setIsRendering(true);
    setRenderNotification("Dispatching render job to pipeline...");

    if (onRender) {
      onRender({ quality, resolution });
    }

    setTimeout(() => {
      setIsRendering(false);
      setRenderNotification("Render queued successfully! Check #queue.");
      setTimeout(() => setRenderNotification(null), 4000);
    }, 1200);
  };

  return (
    <section
      className={className ?? "pt-studio-canvas"}
      aria-label="Studio canvas"
      data-testid="studio-canvas"
    >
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
          <span className="pt-studio-canvas-zoom">{zoom}%</span>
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
            className="pt-studio-canvas-divider"
            onClick={handleZoomActual}
            aria-label="Actual size 100%"
            title="Actual size 100%"
            style={{ background: "none", border: "none", cursor: "pointer", color: "inherit" }}
          >
            100%
          </button>
          <span className="pt-studio-canvas-divider">⌘</span>
        </div>
      </div>

      <div className="pt-studio-canvas-stage">
        <div
          className="pt-studio-canvas-frame"
          style={{
            transform: `scale(${zoom / 100})`,
            transformOrigin: "center center",
            transition: "transform 0.15s ease-out, opacity 0.2s ease",
            opacity: isPreviewLive ? 1 : 0.65,
          }}
        >
          <div className="pt-studio-canvas-preview">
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
          </div>
          <span className="pt-studio-canvas-chip">
            {isPreviewLive ? "LIVE PREVIEW" : "PREVIEW PAUSED"} · 3000 × 3000 PX
          </span>
        </div>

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
            }}
            role="status"
          >
            <span
              className="material-symbols-outlined"
              style={{ fontSize: "16px", color: isRendering ? "var(--pt-primary, #6366f1)" : "#10b981" }}
            >
              {isRendering ? "hourglass_top" : "check_circle"}
            </span>
            {renderNotification}
          </div>
        ) : null}
      </div>

      <footer className="pt-studio-bottom-bar">
        <div className="pt-studio-bottom-bar-inner">
          <div className="pt-studio-bottom-section">
            <span className="pt-studio-bottom-label">QUALITY</span>
            <div className="pt-studio-bottom-quality-pills">
              {(["Low", "Med", "High"] as const).map((q) => (
                <button
                  key={q}
                  type="button"
                  className={`pt-studio-bottom-pill${quality === q ? " pt-studio-bottom-pill-active" : ""}`}
                  onClick={() => setQuality(q)}
                  aria-pressed={quality === q}
                >
                  {q}
                </button>
              ))}
            </div>
          </div>

          <div className="pt-studio-bottom-section">
            <span className="pt-studio-bottom-label">RESOLUTION</span>
            <div className="pt-studio-bottom-resolution">
              {(["720p", "1080p"] as const).map((res) => (
                <button
                  key={res}
                  type="button"
                  className={`pt-studio-bottom-pill${resolution === res ? " pt-studio-bottom-pill-active" : ""}`}
                  onClick={() => setResolution(res)}
                  aria-pressed={resolution === res}
                >
                  {res}
                </button>
              ))}
            </div>
          </div>

          <button
            type="button"
            className={`pt-studio-bottom-preview${isPreviewLive ? "" : " pt-studio-bottom-preview-off"}`}
            aria-pressed={isPreviewLive}
            onClick={() => setIsPreviewLive((live) => !live)}
          >
            <svg
              width="16"
              height="16"
              viewBox="0 0 24 24"
              fill="none"
              aria-hidden="true"
              className="pt-studio-bottom-preview-icon"
            >
              <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="1.5" />
              <path d="M3 12a9 9 0 1018 0" stroke="currentColor" strokeWidth="1.5" />
            </svg>
            {isPreviewLive ? "Preview Live" : "Preview Paused"}
          </button>

          <button
            type="button"
            className="pt-studio-bottom-render"
            onClick={handleRenderClick}
            disabled={isRendering}
            aria-busy={isRendering}
            style={{
              opacity: isRendering ? 0.75 : 1,
              cursor: isRendering ? "not-allowed" : "pointer",
            }}
          >
            <span className="material-symbols-outlined">
              {isRendering ? "hourglass_empty" : "play_arrow"}
            </span>
            {isRendering ? "RENDERING..." : "RENDER"}
          </button>
        </div>
      </footer>

      <span className="pt-studio-canvas-fps">
        {resolution} · 60 FPS
      </span>
    </section>
  );
}
