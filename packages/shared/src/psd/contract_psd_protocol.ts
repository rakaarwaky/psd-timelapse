/**
 * Subsystem protocol contracts for the PSD Timelapse psd feature.
 *
 * Each protocol defines one vertical slice that a capabilities layer
 * must implement. `IPsdValidateProtocol` owns validation; the three
 * layer-edit protocols own immutability-preserving document edits.
 *
 * AES402 contract role — protocols define behavior only, without
 * implementation; mandatory import of taxonomy.
 */

import type {
  LayerIdVO,
  LayerIndexVO,
  PsdDocumentVO,
  PsdValidationVO,
} from "./taxonomy_psd_vo.js";

/** PSD file/document validation protocol. */
export interface IPsdValidateProtocol {
  validatePsdFile(file: File): Promise<PsdValidationVO>;
  validatePsdDocument(document: PsdDocumentVO): PsdValidationVO;
  parsePsdFile(file: File): Promise<PsdDocumentVO>;
}

/** Layer rearrange / sort protocol. */
export interface IPsdLayerRearrangeProtocol {
  rearrangeLayers(
    document: PsdDocumentVO,
    fromIndex: LayerIndexVO,
    toIndex: LayerIndexVO,
  ): PsdDocumentVO;
}

/** Layer visibility toggle protocol. */
export interface IPsdLayerVisibilityProtocol {
  toggleVisibility(
    document: PsdDocumentVO,
    layerId: LayerIdVO,
    visible: boolean,
  ): PsdDocumentVO;
}

/** Layer remove protocol. */
export interface IPsdLayerRemoveProtocol {
  removeLayer(document: PsdDocumentVO, layerId: LayerIdVO): PsdDocumentVO;
}
