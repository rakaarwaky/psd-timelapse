/**
 * PSD layer rearrange / sort capability for the PSD Timelapse psd feature.
 *
 * Implements `IPsdLayerRearrangeProtocol`: moves the layer at `fromIndex`
 * to `toIndex` immutably, shifting other layers. Out-of-range indices are
 * clamped; equal indices return the document unchanged.
 *
 * AES403 capability role — Block 1 declaration, Block 2 protocol impl
 * precedes Block 3 inherent helpers; max 3 type declarations; imports
 * taxonomy + contract(protocol) only; never imports other capabilities.
 */

import type { LayerIndexVO, PsdDocumentVO } from "../../shared/src/psd/taxonomy_psd_vo.js";
import type { IPsdLayerRearrangeProtocol } from "../../shared/src/psd/contract_psd_protocol.js";

// ─── Block 1: Module Declaration ───

// ─── Block 2: Module Contract ───

export class PsdLayerRearrange implements IPsdLayerRearrangeProtocol {
  rearrangeLayers(document: PsdDocumentVO, fromIndex: LayerIndexVO, toIndex: LayerIndexVO): PsdDocumentVO {
    const layers = document.layers.slice();
    const count = layers.length;
    if (count === 0 || fromIndex.value === toIndex.value) {
      return document;
    }

    const from = Math.max(0, Math.min(count - 1, fromIndex.value));
    const to = Math.max(0, Math.min(count - 1, toIndex.value));

    const [moved] = layers.splice(from, 1);
    layers.splice(to, 0, moved);

    return {
      ...document,
      layers,
      layerCount: layers.length,
    };
  }
}

// ─── Block 3: Module Helpers ───
