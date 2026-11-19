import {
  useState,
  useEffect,
  type JSX,
  type MouseEvent as ReactMouseEvent,
} from "react";

/**
 * Layers panel (role: component).
 *
 * Passive surface: all data flows through props. The panel renders only
 * the layer stack — LAYERS header with count badge, search filter, and
 * scrollable layer rows with visibility toggle and select.
 *
 * File upload, drag-drop, and re-inspection live in StudioCanvas.
 * (AES201 / AES406 — no smart logic here.)
 */

export interface StudioLayerRow {
  readonly id: string; // synthetic, stable ("layer-0"...)
  readonly label: string; // LayerPayload.name
  readonly visible: boolean; // LayerPayload.visible
  readonly classification?: string;
}

export interface StudioFileMeta {
  readonly name: string; // user's file name
  readonly sizeLabel: string; // "184.2 MB · RGB 16-bit"
  readonly dimensions?: string; // "3000 × 3000"
  readonly layerCount?: number;
}

export interface StudioLayerPanelProps {
  className?: string;
  readonly layers?: readonly StudioLayerRow[];
  readonly onSelectLayer?: (layerId: string) => void;
}

// Fallback layer stack, used only when the `layers` prop is absent
// (no live inspect payload available).
const DEFAULT_LAYERS: readonly StudioLayerRow[] = [
  { id: "L1", label: "Collar & Neck Ribbing", visible: true },
  { id: "L2", label: "Chest Graphic & Print Artwork", visible: true },
  { id: "L3", label: "Front Kangaroo Pocket", visible: true },
  { id: "L4", label: "Shadowing & Fabric Folds", visible: true },
  { id: "L5", label: "Metal Zipper & Drawstring Hardware", visible: true },
  { id: "L6", label: "Sleeve Rib Cuffs & Hem", visible: true },
  { id: "L7", label: "Shoulder & Arm Seam Stitching", visible: true },
  { id: "L8", label: "Base Fabric Body Silhouette", visible: true },
  { id: "L9", label: "Technical Spec Annotations", visible: true },
  { id: "L10", label: "Background Color & Canvas Grid", visible: true },
];

function hiddenLayerIds(layers: readonly StudioLayerRow[]): Set<string> {
  return new Set(
    layers.filter((l) => !l.visible).map((l) => l.id),
  );
}

export function StudioLayerPanel({
  className,
  layers,
  onSelectLayer,
}: StudioLayerPanelProps): JSX.Element {
  const [searchQuery, setSearchQuery] = useState("");
  const [activeLayerId, setActiveLayerId] = useState<string>(
    () => layers?.[0]?.id ?? "L4",
  );
  const [hiddenIds, setHiddenIds] = useState<Set<string>>(
    () => hiddenLayerIds(layers ?? []),
  );

  // Re-sync visibility / focus when the inspected layer set changes
  // (a fresh inspectFull result replaces the fallback stack).
  useEffect(() => {
    setHiddenIds(hiddenLayerIds(layers ?? []));
    setActiveLayerId(layers?.[0]?.id ?? "L4");
  }, [layers]);

  const rawLayers = layers ?? DEFAULT_LAYERS;
  const filteredLayers = rawLayers.filter((l) =>
    l.label.toLowerCase().includes(searchQuery.trim().toLowerCase()),
  );

  const toggleVisibility = (id: string, e: ReactMouseEvent) => {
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

  return (
    <aside
      className={className ?? "pt-studio-sidebar-panel"}
      aria-label="Layer panel"
      data-testid="studio-layer-panel"
    >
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

        <ul className="pt-studio-sidebar-layers-list pt-glass-scrollbar" aria-label="Layer stack">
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
                  {layer.classification ? (
                    <span
                      className="pt-studio-sidebar-layer-class"
                      title={layer.classification}
                      style={{
                        fontSize: "10px",
                        color: "#a5b4fc",
                        background: "rgba(99, 102, 241, 0.12)",
                        border: "1px solid rgba(99, 102, 241, 0.28)",
                        borderRadius: "4px",
                        padding: "0 5px",
                        whiteSpace: "nowrap",
                      }}
                    >
                      {layer.classification}
                    </span>
                  ) : null}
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