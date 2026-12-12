/**
 * PSD layer visibility toggle capability for the PSD Timelapse psd feature.
 *
 * Implements `IPsdLayerVisibilityProtocol`: toggles the `visible` flag of
 * the layer identified by `layerId` immutably. Unknown layerId returns the
 * document unchanged.
 *
 * AES403 capability role — Block 1 declaration, Block 2 protocol impl
 * precedes Block 3 inherent helpers; max 3 type declarations; imports
 * taxonomy + contract(protocol) only; never imports other capabilities.
 */

import type {
  LayerIdVO,
  PsdDocumentVO,
} from "../../shared/src/psd/taxonomy_psd_vo.js";
import type { IPsdLayerVisibilityProtocol } from "../../shared/src/psd/contract_psd_protocol.js";

// ─── Block 1: Module Declaration ───

// ─── Block 2: Module Contract ───

export class PsdLayerVisibility implements IPsdLayerVisibilityProtocol {
  toggleVisibility(
    document: PsdDocumentVO,
    layerId: LayerIdVO,
    visible: boolean,
  ): PsdDocumentVO {
    const index = document.layers.findIndex(
      (layer) => layer.id === layerId.value,
    );
    if (index === -1) {
      return document;
    }

    const layers = document.layers.slice();
    layers[index] = { ...layers[index], visible };

    return {
      ...document,
      layers,
      layerCount: layers.length,
    };
  }
}

// ─── Block 3: Module Helpers ───
