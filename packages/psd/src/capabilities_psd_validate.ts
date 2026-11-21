/**
 * PSD document validation capability for the PSD Timelapse psd feature.
 *
 * Implements `IPsdValidateProtocol`: validates a user-uploaded `.psd`
 * file (extension + magic bytes + Layer and Mask Information section)
 * and an in-memory `PsdDocumentVO`. Stateless aside from injected
 * protocol/utility dependencies; no business calculation beyond
 * validation rules delegated to the shared parser utility.
 *
 * AES403 capability role — Block 1 declaration, Block 2 protocol impl
 * precedes Block 3 inherent helpers; max 3 type declarations; imports
 * taxonomy + contract(protocol) + utility only; never imports other
 * capabilities.
 */

import type {
  PsdDocumentVO,
  PsdValidationVO,
} from "../../shared/src/psd/taxonomy_psd_vo.js";
import type { IPsdValidateProtocol } from "../../shared/src/psd/contract_psd_protocol.js";
import {
  parsePsdLayerCount,
  readPsdHeight,
  readPsdWidth,
  validateFileHeader,
  validateMagicBytes,
  validatePsdDocument,
} from "../../shared/src/psd/utility_psd_parser.js";

// ─── Block 1: Module Declaration ───

// ─── Block 2: Module Contract ───

export class PsdValidate implements IPsdValidateProtocol {
  async validatePsdFile(file: File): Promise<PsdValidationVO> {
    validateFileHeader(file);
    const bytes = await readFileBytes(file);
    if (!validateMagicBytes(bytes)) {
      return {
        valid: false,
        errors: [`Invalid PSD format: missing 8BPS magic bytes in ${file.name}`],
        summary: { name: file.name, sizeBytes: file.size, type: file.type },
        layerCount: 0,
      };
    }
    // Issue #307: walk the header to the Layer and Mask Information
    // section; absent/zero-length or truncated sections are corrupt.
    try {
      const layerCount = parsePsdLayerCount(bytes, file.name);
      return {
        valid: true,
        errors: [],
        summary: {
          name: file.name,
          sizeBytes: file.size,
          type: file.type,
          format: "psd",
          width: readPsdWidth(bytes),
          height: readPsdHeight(bytes),
        },
        layerCount,
      };
    } catch (err) {
      return {
        valid: false,
        errors: [err instanceof Error ? err.message : String(err)],
        summary: { name: file.name, sizeBytes: file.size, type: file.type },
        layerCount: 0,
      };
    }
  }

  validatePsdDocument(document: PsdDocumentVO): PsdValidationVO {
    return validatePsdDocument(document);
  }
}

// ─── Block 3: Module Helpers ───

async function readFileBytes(file: File): Promise<Uint8Array> {
  const bytes = await file.arrayBuffer();
  return new Uint8Array(bytes);
}