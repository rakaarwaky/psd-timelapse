import { useState, useRef, type JSX, type DragEvent, type ChangeEvent } from "react";

const DEFAULT_LAYERS: readonly {
  readonly id: string;
  readonly label: string;
  readonly active?: boolean;
}[] = [
  { id: "L1", label: "Collar & Neck Ribbing" },
  { id: "L2", label: "Chest Graphic & Print Artwork" },
  { id: "L3", label: "Front Kangaroo Pocket" },
  { id: "L4", label: "Shadowing & Fabric Folds", active: true },
  { id: "L5", label: "Metal Zipper & Drawstring Hardware" },
  { id: "L6", label: "Sleeve Rib Cuffs & Hem" },
  { id: "L7", label: "Shoulder & Arm Seam Stitching" },
  { id: "L8", label: "Base Fabric Body Silhouette" },
  { id: "L9", label: "Technical Spec Annotations" },
  { id: "L10", label: "Background Color & Canvas Grid" },
];

export interface StudioLayer {
  readonly id: string;
  readonly label: string;
  readonly visible: boolean;
}

export interface StudioLayerPanelProps {
  className?: string;
  readonly layers?: readonly StudioLayer[];
  readonly onDropFile?: (file: File) => void;
  readonly onSelectLayer?: (layerId: string) => void;
}

export function StudioLayerPanel({
  className,
  layers,
  onDropFile,
  onSelectLayer,
}: StudioLayerPanelProps): JSX.Element {
  const [searchQuery, setSearchQuery] = useState("");
  const [activeLayerId, setActiveLayerId] = useState<string>("L4");
  const [hiddenIds, setHiddenIds] = useState<Set<string>>(new Set());
  const [isDragging, setIsDragging] = useState(false);
  const [fileMeta, setFileMeta] = useState<{ name: string; meta: string }>({
    name: "hoodie_oversize_apparel_design.psd",
    meta: "184.2 MB · RGB 16-bit",
  });

  const fileInputRef = useRef<HTMLInputElement>(null);

  const rawLayers = layers ?? DEFAULT_LAYERS;
  const filteredLayers = rawLayers.filter((l) =>
    l.label.toLowerCase().includes(searchQuery.trim().toLowerCase()),
  );

  const toggleVisibility = (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setHiddenIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  };

  const handleSelect = (id: string) => {
    setActiveLayerId(id);
    onSelectLayer?.(id);
  };

  const processFile = (file: File) => {
    const sizeMb = (file.size / (1024 * 1024)).toFixed(1);
    setFileMeta({
      name: file.name,
      meta: `${sizeMb} MB · RGB 16-bit`,
    });
    onDropFile?.(file);
  };

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      processFile(e.dataTransfer.files[0]);
    }
  };

  const handleFileInputChange = (e: ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      processFile(e.target.files[0]);
    }
  };

  const handleReset = () => {
    setFileMeta({
      name: "hoodie_oversize_apparel_design.psd",
      meta: "184.2 MB · RGB 16-bit",
    });
    setSearchQuery("");
    setHiddenIds(new Set());
    setActiveLayerId("L4");
  };

  return (
    <aside
      className={className ?? "pt-studio-sidebar-panel"}
      aria-label="Source PSD document & layer panel"
      data-testid="studio-layer-panel"
    >
      <input
        type="file"
        ref={fileInputRef}
        style={{ display: "none" }}
        accept=".psd,image/*"
        onChange={handleFileInputChange}
        aria-hidden="true"
        data-testid="studio-file-input"
      />

      <div className="pt-studio-sidebar-header">
        <span className="pt-studio-sidebar-title">SOURCE PSD DOCUMENT</span>
        <button
          type="button"
          className="pt-studio-sidebar-refresh"
          aria-label="Refresh PSD document"
          onClick={handleReset}
        >
          ↻
        </button>
      </div>

      <div className="pt-studio-sidebar-file">
        <div className="pt-studio-sidebar-file-icon">Ps</div>
        <div className="pt-studio-sidebar-file-info">
          <span className="pt-studio-sidebar-file-name" title={fileMeta.name}>
            {fileMeta.name.length > 30 ? `${fileMeta.name.slice(0, 27)}...` : fileMeta.name}
          </span>
          <span className="pt-studio-sidebar-file-meta">{fileMeta.meta}</span>
        </div>
        <button
          type="button"
          className="pt-studio-sidebar-file-menu"
          aria-label="More actions"
        >
          ⋮
        </button>
      </div>

      <div
        className={`pt-studio-sidebar-dropzone${isDragging ? " pt-studio-sidebar-dropzone-drag" : ""}`}
        style={{
          cursor: "pointer",
          borderColor: isDragging ? "var(--pt-primary, #6366f1)" : undefined,
          backgroundColor: isDragging ? "rgba(99, 102, 241, 0.08)" : undefined,
          transition: "all 0.2s ease",
        }}
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
        onClick={() => fileInputRef.current?.click()}
        role="button"
        tabIndex={0}
        aria-label="Drop PSD file or click to browse"
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            fileInputRef.current?.click();
          }
        }}
      >
        <span className="pt-studio-sidebar-dropzone-icon">☁</span>
        <span className="pt-studio-sidebar-dropzone-label">
          {isDragging ? "Drop PSD file to inspect" : "Click or drag new .PSD to replace"}
        </span>
        <span className="pt-studio-sidebar-dropzone-hint">
          Photoshop CC 2024+ · Max 500 MB
        </span>
      </div>

      <div className="pt-studio-sidebar-layers">
        <div className="pt-studio-sidebar-layers-header">
          <svg
            width="16"
            height="16"
            viewBox="0 0 24 24"
            fill="none"
            aria-hidden="true"
            className="pt-studio-sidebar-layers-icon"
          >
            <path
              d="M3 3h18v18H3Z"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinejoin="round"
            />
            <path d="M3 9h18M3 15h18M9 3v18" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
          </svg>
          <span className="pt-studio-sidebar-layers-title">LAYERS</span>
          <span className="pt-studio-sidebar-layers-count">
            {filteredLayers.length}
          </span>
        </div>

        <div className="pt-studio-sidebar-layers-search">
          <span className="material-symbols-outlined">search</span>
          <input
            type="text"
            placeholder="Search layer name or tag..."
            aria-label="Search layers"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
          {searchQuery ? (
            <button
              type="button"
              onClick={() => setSearchQuery("")}
              style={{
                background: "none",
                border: "none",
                color: "var(--pt-muted, #8b919d)",
                cursor: "pointer",
                padding: "0 4px",
              }}
              aria-label="Clear layer search"
            >
              ✕
            </button>
          ) : null}
        </div>

        <ul className="pt-studio-sidebar-layers-list" aria-label="Layer stack">
          {filteredLayers.length > 0 ? (
            filteredLayers.map((layer) => {
              const isHidden = hiddenIds.has(layer.id);
              const isActive = activeLayerId === layer.id;
              return (
                <li
                  key={layer.id}
                  className={`pt-studio-sidebar-layer-row ${isActive ? "pt-studio-sidebar-layer-active" : ""}`}
                  style={{
                    opacity: isHidden ? 0.4 : 1,
                    cursor: "pointer",
                    transition: "opacity 0.2s ease",
                  }}
                  onClick={() => handleSelect(layer.id)}
                >
                  <span className="pt-studio-sidebar-layer-id">{layer.id}</span>
                  <span className="pt-studio-sidebar-layer-label">{layer.label}</span>
                  <button
                    type="button"
                    className="pt-studio-sidebar-layer-visibility"
                    aria-label={`Toggle visibility for layer ${layer.label}`}
                    onClick={(e) => toggleVisibility(layer.id, e)}
                    style={{
                      background: "none",
                      border: "none",
                      color: isHidden ? "var(--pt-muted, #8b919d)" : "inherit",
                      cursor: "pointer",
                      padding: "2px",
                    }}
                  >
                    {isHidden ? "Ø" : "👁"}
                  </button>
                  <button
                    type="button"
                    className="pt-studio-sidebar-layer-menu"
                    aria-label={`Layer options ${layer.label}`}
                    onClick={(e) => e.stopPropagation()}
                  >
                    ⋮
                  </button>
                </li>
              );
            })
          ) : (
            <li
              style={{
                padding: "1rem 0.5rem",
                textAlign: "center",
                color: "var(--pt-muted, #8b919d)",
                fontSize: "12px",
              }}
            >
              No layers matching &quot;{searchQuery}&quot;
            </li>
          )}
        </ul>
      </div>
    </aside>
  );
}
