/**
 * Domain value objects for the PSD Timelapse psd feature.
 *
 * Stable domain language for the client-side PSD document model:
 * parsed PSD document, individual layers, bounds, file info,
 * aggregate execute envelope, validation result, and edit result.
 *
 * AES401 taxonomy role — VOs and constants may use primitives; errors
 * use VOs/constants instead of primitives; no business rules, no
 * cross-layer imports.
 */

// ── File info ──────────────────────────────────────────────

export interface PsdFileInfoVO {
  readonly name: string;
  readonly sizeBytes: number;
  readonly type: string;
}

// ── Layer bounds ───────────────────────────────────────────

export interface LayerBoundsVO {
  readonly x: number;
  readonly y: number;
  readonly width: number;
  readonly height: number;
}

// ── Layer identity / position ──────────────────────────────

export interface LayerIdVO {
  readonly value: string;
}

export interface LayerIndexVO {
  readonly value: number;
}

// ── Layer ──────────────────────────────────────────────────

export interface LayerVO {
  readonly id: string;            // synthetic stable id, e.g. "layer-0"
  readonly name: string;
  readonly visible: boolean;
  readonly bounds: LayerBoundsVO;
  readonly classification?: string;
}

// ── PSD document ───────────────────────────────────────────

export interface PsdDocumentVO {
  readonly width: number;
  readonly height: number;
  readonly layerCount: number;
  readonly layers: readonly LayerVO[];
  readonly colorMode?: string;
  /**
   * Optional composite preview image (object URL or data URL) for the
   * canvas. Populated by the backend inspect endpoint; undefined while
   * the composite is unavailable so the canvas falls back to the
   * placeholder.
   */
  readonly previewUrl?: string;
  readonly sourceFile?: PsdFileInfoVO;
}

// LayerIdVO and LayerIndexVO are declared once above (Layer identity / position).

// ── Error taxonomy value objects ─────────────────────────

export interface PsdErrorCodeVO {
  readonly value: string;
}

export interface PsdErrorMessageVO {
  readonly value: string;
}

export interface PsdErrorRetryableVO {
  readonly value: boolean;
}

export interface PsdErrorStatusVO {
  readonly value: number;
}

export interface PsdErrorCauseVO {
  readonly value: Error;
}

// ── Edit operation union ───────────────────────────────────

export type PsdEditOperationVO =
  | "validate"
  | "parse"
  | "rearrange_layers"
  | "toggle_visibility"
  | "remove_layer";

// ── Aggregate execute envelope ─────────────────────────────

export interface PsdExecuteInput {
  readonly operation: PsdEditOperationVO;
  readonly file?: File;
  readonly document?: PsdDocumentVO;
  readonly layerId?: string;
  readonly visible?: boolean;
  readonly fromIndex?: number;
  readonly toIndex?: number;
}

export interface PsdExecuteOutput {
  readonly operation: PsdEditOperationVO;
  readonly validation?: PsdValidationVO;
  readonly document?: PsdDocumentVO;
  readonly editResult?: PsdEditResultVO;
  readonly blob?: Blob;
}

// ── Validation result ──────────────────────────────────────

export interface PsdValidationVO {
  readonly valid: boolean;
  readonly errors: readonly string[];
  readonly summary: Record<string, unknown>;
  readonly layerCount: number;
}

// ── Edit result ────────────────────────────────────────────

export interface PsdEditResultVO {
  readonly ok: boolean;
  readonly editedLayerId?: string;
  readonly layerCount: number;
  readonly errors?: readonly string[]; // populated when ok === false
}

// ── Parsed layer (used by utility parser) ──────────────────

export interface ParsedLayerVO {
  readonly id: string;
  readonly name: string;
  readonly visible: boolean;
  readonly bounds: LayerBoundsVO;
}

// ── Security audit event ───────────────────────────────────

export interface PsdSecurityAuditEventVO {
  readonly code: string;
  readonly fileName: string;
  readonly sizeBytes: number;
  readonly at: number;
}
