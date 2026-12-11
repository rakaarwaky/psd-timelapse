import {
  useState,
  useEffect,
  useRef,
  type JSX,
  type MouseEvent as ReactMouseEvent,
  type DragEvent as ReactDragEvent,
} from "react";

/**
 * Layers panel (role: component).
 *
 * Passive surface: all data flows through props. The panel renders only
 * the layer stack — LAYERS header with count badge, search filter, and
 * scrollable layer rows with visibility toggle and select.
 *
 * Without a live inspect payload (no PSD imported) the panel renders an
 * empty-state message instead of any placeholder layers.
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
  readonly activeLayerId?: string;
  readonly onSelectLayer?: (layerId: string) => void;
  readonly onRemoveLayer?: (layerId: string) => void;
  readonly onRearrangeLayers?: (fromIndex: number, toIndex: number) => void;
  readonly onToggleVisibility?: (layerId: string, visible: boolean) => void;
}

function hiddenLayerIds(layers: readonly StudioLayerRow[]): Set<string> {
  return new Set(layers.filter((l) => !l.visible).map((l) => l.id));
}

export function StudioLayerPanel({
  className,
  layers,
  activeLayerId: controlledActiveLayerId,
  onSelectLayer,
  onRemoveLayer,
  onRearrangeLayers,
  onToggleVisibility,
}: StudioLayerPanelProps): JSX.Element {
  const [searchQuery, setSearchQuery] = useState("");
  const [internalActiveLayerId, setInternalActiveLayerId] = useState<string>(
    () => controlledActiveLayerId ?? layers?.[0]?.id ?? "",
  );
  const activeLayerId = controlledActiveLayerId ?? internalActiveLayerId;
  const [hiddenIds, setHiddenIds] = useState<Set<string>>(() =>
    hiddenLayerIds(layers ?? []),
  );
  const [openMenuId, setOpenMenuId] = useState<string | null>(null);
  const [draggingId, setDraggingId] = useState<string | null>(null);
  const [dragOverId, setDragOverId] = useState<string | null>(null);
  const dragCounterRef = useRef<Record<string, number>>({});

  // Outside-click and keyboard escape dismissal for the active layer menu
  useEffect(() => {
    if (!openMenuId) return;
    const handleOutsideClick = (e: MouseEvent) => {
      const target = e.target as HTMLElement | null;
      if (
        target &&
        !target.closest(".pt-studio-sidebar-layer-menu") &&
        !target.closest(".pt-studio-sidebar-layer-menu-dropdown")
      ) {
        setOpenMenuId(null);
      }
    };
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setOpenMenuId(null);
      }
    };
    document.addEventListener("mousedown", handleOutsideClick);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handleOutsideClick);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [openMenuId]);

  // Re-sync visibility / focus when the inspected layer set changes
  // (a fresh inspectFull result replaces the current stack).
  useEffect(() => {
    setHiddenIds(hiddenLayerIds(layers ?? []));
    setInternalActiveLayerId((prev) => {
      if (layers && layers.some((l) => l.id === prev)) {
        return prev;
      }
      return layers?.[0]?.id ?? "";
    });
  }, [layers]);

  const rawLayers = layers ?? [];
  const filteredLayers = rawLayers.filter((l) =>
    l.label.toLowerCase().includes(searchQuery.trim().toLowerCase()),
  );

  const toggleVisibility = (id: string, e: ReactMouseEvent) => {
    e.stopPropagation();
    // Is this layer currently hidden? The new visibility is the inverse of
    // the hidden state: hidden → visible, visible → hidden.
    const currentlyHidden = hiddenIds.has(id);
    onToggleVisibility?.(id, currentlyHidden);
    // Optimistically reflect locally; backend may revert on failure.
    setHiddenIds((prev) => {
      const next = new Set(prev);
      if (!currentlyHidden) next.add(id);
      else next.delete(id);
      return next;
    });
  };

  const handleSelect = (id: string) => {
    setInternalActiveLayerId(id);
    onSelectLayer?.(id);
  };

  const toggleMenu = (id: string, e: ReactMouseEvent) => {
    e.stopPropagation();
    setOpenMenuId((prev) => (prev === id ? null : id));
  };

  const handleRemove = (id: string, e: ReactMouseEvent) => {
    e.stopPropagation();
    setOpenMenuId(null);
    onRemoveLayer?.(id);
  };

  // Reorder is expressed as absolute indices into the full layer array.
  // Indices are resolved from the (possibly filtered) rendered rows against
  // the underlying `rawLayers` order so search filtering cannot corrupt them.
  const resolveIndex = (id: string): number =>
    rawLayers.findIndex((l) => l.id === id);

  const handleDragStart = (id: string, e: ReactDragEvent) => {
    setDraggingId(id);
    e.dataTransfer.effectAllowed = "move";
    e.dataTransfer.setData("text/plain", id);
  };

  const handleDragOver = (id: string, e: ReactDragEvent) => {
    if (!draggingId || draggingId === id) return;
    e.preventDefault();
    e.dataTransfer.dropEffect = "move";
  };

  const handleDragEnter = (id: string, e: ReactDragEvent) => {
    e.preventDefault();
    if (!draggingId || draggingId === id) return;
    dragCounterRef.current[id] = (dragCounterRef.current[id] ?? 0) + 1;
    setDragOverId(id);
  };

  const handleDragLeave = (id: string, e: ReactDragEvent) => {
    e.preventDefault();
    if (!draggingId || draggingId === id) return;
    const count = (dragCounterRef.current[id] ?? 1) - 1;
    dragCounterRef.current[id] = Math.max(0, count);
    if (count <= 0) {
      setDragOverId((prev) => (prev === id ? null : prev));
    }
  };

  const handleDrop = (toId: string, e: ReactDragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    dragCounterRef.current = {};
    setDragOverId(null);
    const sourceId = draggingId;
    setDraggingId(null);
    if (!sourceId || sourceId === toId) return;
    const fromIndex = resolveIndex(sourceId);
    const toIndex = resolveIndex(toId);
    if (fromIndex === -1 || toIndex === -1) return;
    onRearrangeLayers?.(fromIndex, toIndex);
  };

  const handleDragEnd = () => {
    dragCounterRef.current = {};
    setDraggingId(null);
    setDragOverId(null);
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
            <path
              d="M3 9h18M3 15h18M9 3v18"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinecap="round"
            />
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

        <ul
          className="pt-studio-sidebar-layers-list pt-glass-scrollbar"
          aria-label="Layer stack"
        >
          {rawLayers.length === 0 ? (
            <li
              className="pt-studio-sidebar-layer-empty"
              style={{
                padding: "1rem 0.5rem",
                textAlign: "center",
                color: "var(--pt-muted, #8b919d)",
                fontSize: "12px",
              }}
            >
              No PSD imported yet. Upload or Drop a .psd file.
            </li>
          ) : filteredLayers.length === 0 ? (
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
          ) : (
            filteredLayers.map((layer) => {
              const isHidden = hiddenIds.has(layer.id);
              const isActive = activeLayerId === layer.id;
              const isDragging = draggingId === layer.id;
              const isDragOver = dragOverId === layer.id;
              return (
                <li
                  key={layer.id}
                  className={`pt-studio-sidebar-layer-row ${isActive ? "pt-studio-sidebar-layer-active" : ""} ${isDragging ? "pt-studio-sidebar-layer-dragging" : ""} ${isDragOver ? "pt-studio-sidebar-layer-drag-over" : ""}`}
                  data-testid={`studio-layer-row-${layer.id}`}
                  style={{
                    opacity: isHidden ? 0.4 : 1,
                    cursor: "pointer",
                    transition: "opacity 0.2s ease",
                  }}
                  draggable={Boolean(onRearrangeLayers)}
                  onDragStart={(e) => handleDragStart(layer.id, e)}
                  onDragOver={(e) => handleDragOver(layer.id, e)}
                  onDragEnter={(e) => handleDragEnter(layer.id, e)}
                  onDragLeave={(e) => handleDragLeave(layer.id, e)}
                  onDrop={(e) => handleDrop(layer.id, e)}
                  onDragEnd={handleDragEnd}
                  onClick={() => handleSelect(layer.id)}
                >
                  <span className="pt-studio-sidebar-layer-id">{layer.id}</span>
                  <span className="pt-studio-sidebar-layer-label">
                    {layer.label}
                  </span>
                  {layer.classification ? (
                    <span
                      className="pt-studio-sidebar-layer-class"
                      title={layer.classification}
                      style={{
                        fontSize: "10px",
                        color: "#e2e6ee",
                        background: "rgba(255, 255, 255, 0.08)",
                        border: "1px solid rgba(255, 255, 255, 0.2)",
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
                    aria-expanded={openMenuId === layer.id}
                    onClick={(e) => toggleMenu(layer.id, e)}
                  >
                    ⋮
                  </button>
                  {openMenuId === layer.id ? (
                    <ul
                      className="pt-studio-sidebar-layer-menu-dropdown"
                      role="menu"
                      aria-label={`Layer actions for ${layer.label}`}
                      onClick={(e) => e.stopPropagation()}
                      onBlur={() => setOpenMenuId(null)}
                    >
                      <li
                        className="pt-studio-sidebar-layer-menu-item"
                        role="menuitem"
                        tabIndex={0}
                        data-testid={`studio-layer-remove-${layer.id}`}
                        onClick={(e) => handleRemove(layer.id, e)}
                        onKeyDown={(e) => {
                          if (e.key === "Enter" || e.key === " ") {
                            e.preventDefault();
                            handleRemove(
                              layer.id,
                              e as unknown as ReactMouseEvent,
                            );
                          }
                        }}
                      >
                        Remove
                      </li>
                    </ul>
                  ) : null}
                </li>
              );
            })
          )}
        </ul>
      </div>
    </aside>
  );
}
