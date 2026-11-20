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

import type { PsdDocumentVO } from "./taxonomy_psd_vo.js";

/** PSD file/document validation protocol. */
export interface IPsdValidateProtocol {
  validatePsdFile(file: File): Promise<{ valid: boolean; errors: readonly string[]; summary: Record<string, unknown>; layerCount: number }>;
  validatePsdDocument(document: PsdDocumentVO): { valid: boolean; errors: readonly string[]; summary: Record<string, unknown>; layerCount: number };
}

/** Layer rearrange / sort protocol. */
export interface IPsdLayerRearrangeProtocol {
  rearrangeLayers(document: PsdDocumentVO, fromIndex: number, toIndex: number): PsdDocumentVO;
}

/** Layer visibility toggle protocol. */
export interface IPsdLayerVisibilityProtocol {
  toggleVisibility(document: PsdDocumentVO, layerId: string, visible: boolean): PsdDocumentVO;
}

/** Layer remove protocol. */
export interface IPsdLayerRemoveProtocol {
  removeLayer(document: PsdDocumentVO, layerId: string): PsdDocumentVO;
}
