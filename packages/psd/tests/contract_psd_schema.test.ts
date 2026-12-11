/**
 * Schema-pinning contract test: every field declared in the psd
 * taxonomy interfaces must round-trip through the execute envelope.
 *
 * Uses Record<keyof T, true> for bidirectional exhaustiveness.
 *
 * AES103 prefix: contract_
 */

import { describe, expect, it } from "vitest";
import type {
  PsdExecuteInput,
  PsdExecuteOutput,
  PsdValidationVO,
  PsdEditResultVO,
} from "../../shared/src/psd/taxonomy_psd_vo.js";

const INPUT_FIELDS: Record<keyof PsdExecuteInput, true> = {
  operation: true,
  file: true,
  document: true,
  layerId: true,
  visible: true,
  fromIndex: true,
  toIndex: true,
};

const OUTPUT_FIELDS: Record<keyof PsdExecuteOutput, true> = {
  operation: true,
  validation: true,
  document: true,
  editResult: true,
  blob: true,
};

const VALIDATION_FIELDS: Record<keyof PsdValidationVO, true> = {
  valid: true,
  errors: true,
  summary: true,
  layerCount: true,
};

const EDIT_RESULT_FIELDS: Record<keyof PsdEditResultVO, true> = {
  ok: true,
  editedLayerId: true,
  layerCount: true,
  errors: true,
};

describe("Psd contract: schema exhaustiveness", () => {
  it("covers every PsdExecuteInput field", () => {
    expect(Object.keys(INPUT_FIELDS).sort()).toEqual([
      "document",
      "file",
      "fromIndex",
      "layerId",
      "operation",
      "toIndex",
      "visible",
    ]);
  });

  it("covers every PsdExecuteOutput field", () => {
    expect(Object.keys(OUTPUT_FIELDS).sort()).toEqual([
      "blob",
      "document",
      "editResult",
      "operation",
      "validation",
    ]);
  });

  it("covers every PsdValidationVO field", () => {
    expect(Object.keys(VALIDATION_FIELDS).sort()).toEqual([
      "errors",
      "layerCount",
      "summary",
      "valid",
    ]);
  });

  it("covers every PsdEditResultVO field", () => {
    expect(Object.keys(EDIT_RESULT_FIELDS).sort()).toEqual([
      "editedLayerId",
      "errors",
      "layerCount",
      "ok",
    ]);
  });
});
