/**
 * PSD document validation capability for the PSD Timelapse psd feature.
 *
 * Implements `IPsdValidateProtocol`: validates a user-uploaded `.psd`
 * file (extension + magic bytes + Layer and Mask Information section)
 * and an in-memory `PsdDocumentVO`. Stateless aside from injected
 * protocol/utility dependencies and an optional security audit sink;
 * no business calculation beyond validation rules delegated to the
 * shared parser utility.
 *
 * Validation failures throw `PsdValidationError` with a structured
 * `code` (INVALID_EXTENSION, FILE_TOO_LARGE, INVALID_FORMAT,
 * TRUNCATED_LAYER_INFO, LAYER_COUNT_EXCEEDS_MAX); the orchestrator
 * boundary maps the throw to a `PsdValidationVO` so `execute` never
 * rejects for a validation failure. A zero-length Layer and Mask
 * Information section is a valid empty PSD (layerCount 0).
 *
 * AES403 capability role — Block 1 declaration, Block 2 protocol impl
 * precedes Block 3 inherent helpers; max 3 type declarations; imports
 * taxonomy + contract(protocol) + utility only; never imports other
 * capabilities.
 */

import type {
  PsdDocumentVO,
  PsdSecurityAuditEventVO,
  PsdValidationVO,
} from "../../shared/src/psd/taxonomy_psd_vo.js";
import type { IPsdValidateProtocol } from "../../shared/src/psd/contract_psd_protocol.js";
import { PsdValidationError } from "../../shared/src/psd/taxonomy_psd_error.js";
import {
  parsePsdFile as parsePsdFileUtility,
  parsePsdLayerCount,
  readFileBytes,
  readPsdHeight,
  readPsdWidth,
  validateFileHeader,
  validateMagicBytes,
  validatePsdDocument as validatePsdDocumentUtility,
} from "../../shared/src/psd/utility_psd_parser.js";

// ─── Block 1: Module Declaration ───

/** Optional structured security audit sink; one event per rejected upload. */
export interface PsdSecurityAuditSink {
  record(event: PsdSecurityAuditEventVO): void;
}

export type PsdValidateDeps = {
  readonly audit?: PsdSecurityAuditSink;
};

// ─── Block 2: Module Contract ───

export class PsdValidate implements IPsdValidateProtocol {
  private readonly audit?: PsdSecurityAuditSink;

  constructor(deps: PsdValidateDeps = {}) {
    this.audit = deps.audit;
  }

  async validatePsdFile(file: File): Promise<PsdValidationVO> {
    // Enforce extension + size before materializing the whole buffer so
    // an oversized File is rejected without allocating a proportional read.
    this.validateHeader(file);

    const bytes = await readFileBytes(file);

    if (!validateMagicBytes(bytes)) {
      this.recordAudit("INVALID_FORMAT", file);
      throw new PsdValidationError(
        {
          value: `Invalid PSD format: missing 8BPS magic bytes in ${file.name}`,
        },
        { value: "INVALID_FORMAT" },
      );
    }

    // Walk the header to the Layer and Mask Information section; a
    // truncated section is corrupt, a zero-length section is an empty PSD.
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
      const code =
        err instanceof PsdValidationError
          ? err.code.value
          : "PSD_VALIDATION_ERROR";
      this.recordAudit(code, file);
      throw err;
    }
  }

  validatePsdDocument(document: PsdDocumentVO): PsdValidationVO {
    return validatePsdDocumentUtility(document);
  }

  async parsePsdFile(file: File): Promise<PsdDocumentVO> {
    // Enforce extension + size before reading so an oversized File is
    // rejected without allocating a proportional buffer.
    this.validateHeader(file);
    try {
      return await parsePsdFileUtility(file);
    } catch (err) {
      const code =
        err instanceof PsdValidationError
          ? err.code.value
          : "PSD_VALIDATION_ERROR";
      this.recordAudit(code, file);
      throw err;
    }
  }

  // ─── Block 3: Module Helpers ───

  /** Extension + size gate; records a security event and throws on rejection. */
  private validateHeader(file: File): void {
    try {
      validateFileHeader(file);
    } catch (err) {
      const code =
        err instanceof PsdValidationError
          ? err.code.value
          : "PSD_VALIDATION_ERROR";
      this.recordAudit(code, file);
      throw err;
    }
  }

  private recordAudit(code: string, file: File): void {
    this.audit?.record({
      code,
      fileName: file.name,
      sizeBytes: file.size,
      at: Date.now(),
    });
  }
}
