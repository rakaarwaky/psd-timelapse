import type { JSX } from "react";

const LAYERS: readonly {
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

/**
 * Right sidebar source PSD document + layer list (role: component).
 * Matches the reference UI: SOURCE PSD DOCUMENT header, file info,
 * drop zone, LAYERS list with visibility toggles.
 */
export interface StudioLayerPanelProps {
  className?: string;
}

export function StudioLayerPanel({
  className,
}: StudioLayerPanelProps): JSX.Element {
  return (
    <aside
      className={className ?? "pt-studio-sidebar-panel"}
      aria-label="Source PSD document & layer panel"
      data-testid="studio-layer-panel"
    >
      <div className="pt-studio-sidebar-header">
        <span className="pt-studio-sidebar-title">SOURCE PSD DOCUMENT</span>
        <button
          type="button"
          className="pt-studio-sidebar-refresh"
          aria-label="Refresh PSD document"
        >
          ↻
        </button>
      </div>

      <div className="pt-studio-sidebar-file">
        <div className="pt-studio-sidebar-file-icon">Ps</div>
        <div className="pt-studio-sidebar-file-info">
          <span className="pt-studio-sidebar-file-name">
            hoodie_oversize_apparel_design...
          </span>
          <span className="pt-studio-sidebar-file-meta">
            184.2 MB · RGB 16-bit
          </span>
        </div>
        <button
          type="button"
          className="pt-studio-sidebar-file-menu"
          aria-label="More actions"
        >
          ⋮
        </button>
      </div>

      <div className="pt-studio-sidebar-dropzone">
        <span className="pt-studio-sidebar-dropzone-icon">☁</span>
        <span className="pt-studio-sidebar-dropzone-label">
          Click or drag new .PSD to replace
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
          <span className="pt-studio-sidebar-layers-count">{LAYERS.length}</span>
        </div>

        <div className="pt-studio-sidebar-layers-search">
          <span className="material-symbols-outlined">search</span>
          <input
            type="text"
            placeholder="Search layer name or tag..."
            aria-label="Search layers"
            readOnly
          />
        </div>

        <ul className="pt-studio-sidebar-layers-list" aria-label="Layer stack">
          {LAYERS.map((layer) => (
            <li
              key={layer.id}
              className={`pt-studio-sidebar-layer-row ${layer.active ? "pt-studio-sidebar-layer-active" : ""}`}
            >
              <span className="pt-studio-sidebar-layer-id">{layer.id}</span>
              <span className="pt-studio-sidebar-layer-label">{layer.label}</span>
              <span
                className="pt-studio-sidebar-layer-visibility"
                aria-hidden="true"
              >
                👁
              </span>
              <button
                type="button"
                className="pt-studio-sidebar-layer-menu"
                aria-label={`Layer options ${layer.label}`}
              >
                ⋮
              </button>
            </li>
          ))}
        </ul>
      </div>
    </aside>
  );
}