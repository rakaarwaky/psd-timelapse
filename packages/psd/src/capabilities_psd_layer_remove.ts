/**
 * PSD layer remove capability for the PSD Timelapse psd feature.
 *
 * Implements `IPsdLayerRemoveProtocol`: removes the layer identified by
 * `layerId` immutably and decrements `layerCount`. Unknown layerId returns
 * the document unchanged.
 *
 * AES403 capability role — Block 1 declaration, Block 2 protocol impl
 * precedes Block 3 inherent helpers; max 3 type declarations; imports
 * taxonomy + contract(protocol) only; never imports other capabilities.
 */

import type {
  LayerIdVO,
  PsdDocumentVO,
} from "../../shared/src/psd/taxonomy_psd_vo.js";
import type { IPsdLayerRemoveProtocol } from "../../shared/src/psd/contract_psd_protocol.js";

// ─── Block 1: Module Declaration ───

// ─── Block 2: Module Contract ───

export class PsdLayerRemove implements IPsdLayerRemoveProtocol {
  removeLayer(document: PsdDocumentVO, layerId: LayerIdVO): PsdDocumentVO {
    const index = document.layers.findIndex(
      (layer) => layer.id === layerId.value,
    );
    if (index === -1) {
      return document;
    }

    const layers = document.layers.filter((_, i) => i !== index);

    return {
      ...document,
      layers,
      layerCount: layers.length,
    };
  }
}

// ─── Block 3: Module Helpers ───
