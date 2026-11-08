import type { JSX } from "react";

/**
 * Passive surface sub-component (role: component). Renders the floating
 * layer-decomposition inspector inside the canvas mockup: a stacked list of
 * layer rows (L08, L04, L01) with opacity and blend-mode labels. Styled from
 * shared `--pt-*` tokens / `.pt-*` classes; no architectural imports (AES406).
 */
export interface LayerDecompositionInspectorProps {
  className?: string;
}

export function LayerDecompositionInspector({
  className,
}: LayerDecompositionInspectorProps): JSX.Element {
  const rows = [
    { id: "L08", label: "Chest Pocket", opacity: "82%", blend: "Normal" },
    { id: "L04", label: "Embroidery", opacity: "64%", blend: "Overlay" },
    { id: "L01", label: "Base Fabric", opacity: "100%", blend: "Multiply" },
  ] as const;

  return (
    <aside
      className={className ?? "pt-layer-inspector pt-glass-elevated"}
      aria-label="Layer decomposition inspector"
      data-testid="layer-decomposition-inspector"
    >
      <div className="pt-layer-inspector-header">
        <svg
          width="13"
          height="13"
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <path
            d="m12 2 9 5-9 5-9-5 9-5Z"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinejoin="round"
          />
          <path
            d="m3 12 9 5 9-5"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinejoin="round"
          />
          <path
            d="m3 17 9 5 9-5"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinejoin="round"
          />
        </svg>
        <span>LAYERS</span>
      </div>

      <ul className="pt-layer-list" aria-label="Decomposed layer stack">
        {rows.map((row) => (
          <li key={row.id} className="pt-layer-row">
            <span className="pt-layer-id">{row.id}</span>
            <span className="pt-layer-label">{row.label}</span>
            <span className="pt-layer-meta">
              {row.opacity}&thinsp;·&thinsp;{row.blend}
            </span>
          </li>
        ))}
      </ul>
    </aside>
  );
}
