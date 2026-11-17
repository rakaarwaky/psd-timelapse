/**
 * Schema-pinning contract test: every field declared in the client
 * taxonomy_client_response.ts interfaces must exist in the live OpenAPI
 * snapshot produced by dump_openapi.py.
 *
 * Uses Record<keyof T, true> for bidirectional exhaustiveness —
 * adding a field to the TS interface without a matching schema field,
 * or vice-versa, causes a compile-time or runtime failure.
 *
 * AES103 prefix: contract_
 */

import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

import type {
  HealthResponsePayload,
  ConfigResponsePayload,
  InspectResponsePayload,
  RunHandleResponsePayload,
  ProgressResponsePayload,
  RunResultResponsePayload,
  CancelResponsePayload,
  RunViewResponsePayload,
  OutputMetaResponsePayload,
  LayerPayload,
  RunErrorDetailPayload,
} from "../../shared/src/client/taxonomy_client_response.js";

const here = dirname(fileURLToPath(import.meta.url));
const fixturePath = join(here, "../../../fixtures/openapi.json");

interface OpenApiSchema {
  components: {
    schemas: Record<string, { properties?: Record<string, unknown> }>;
  };
}

function loadSchema(): OpenApiSchema {
  const raw = readFileSync(fixturePath, "utf8");
  return JSON.parse(raw) as OpenApiSchema;
}

function schemaKeys(schema: OpenApiSchema, name: string): string[] {
  const entry = schema.components.schemas[name];
  return entry?.properties ? Object.keys(entry.properties).sort() : [];
}

// ── Exhaustive field maps ────────────────────────────────
// Record<keyof T, true> ensures compile-time parity with the TS interface.
const HEALTH_FIELDS: Record<keyof HealthResponsePayload, true> = {
  status: true,
  state: true,
};

const CONFIG_FIELDS: Record<keyof ConfigResponsePayload, true> = {
  width: true,
  height: true,
  fps: true,
  codec: true,
  crf: true,
  preset: true,
  pixel_format: true,
  output_dir: true,
  workspace_dir: true,
  cleanup_on_failure: true,
};

const INSPECT_FIELDS: Record<keyof InspectResponsePayload, true> = {
  valid: true,
  summary: true,
  layer_count: true,
  layers: true,
};

const LAYER_FIELDS: Record<keyof LayerPayload, true> = {
  name: true,
  classification: true,
  reveal_style: true,
  bounds: true,
  visible: true,
};

const RUN_HANDLE_FIELDS: Record<keyof RunHandleResponsePayload, true> = {
  run_id: true,
  state: true,
  input_path: true,
};

const PROGRESS_FIELDS: Record<keyof ProgressResponsePayload, true> = {
  run_id: true,
  stage: true,
  current: true,
  total: true,
  percent: true,
  message: true,
};

const RUN_ERROR_FIELDS: Record<keyof RunErrorDetailPayload, true> = {
  code: true,
  message: true,
  stage: true,
};

const RUN_RESULT_FIELDS: Record<keyof RunResultResponsePayload, true> = {
  run_id: true,
  state: true,
  input_path: true,
  video_path: true,
  scripting_manifest_path: true,
  animator_manifest_path: true,
  total_frames: true,
  fps: true,
  error: true,
};

const CANCEL_FIELDS: Record<keyof CancelResponsePayload, true> = {
  cancelled: true,
};

const RUN_VIEW_FIELDS: Record<keyof RunViewResponsePayload, true> = {
  run_id: true,
  stage: true,
  progress: true,
  output_path: true,
  error: true,
};

const OUTPUT_META_FIELDS: Record<keyof OutputMetaResponsePayload, true> = {
  available: true,
  video_path: true,
  size_bytes: true,
  state: true,
};

// ── Test mapping ─────────────────────────────────────────
const SCHEMA_MAP: [string, Record<string, true>][] = [
  ["HealthResponse", HEALTH_FIELDS],
  ["ConfigResponse", CONFIG_FIELDS],
  ["InspectResponse", INSPECT_FIELDS],
  ["InspectLayerResponse", LAYER_FIELDS],
  ["RunHandleResponse", RUN_HANDLE_FIELDS],
  ["ProgressResponse", PROGRESS_FIELDS],
  ["RunErrorDetail", RUN_ERROR_FIELDS],
  ["RunResultResponse", RUN_RESULT_FIELDS],
  ["CancelResponse", CANCEL_FIELDS],
  ["RunViewResponse", RUN_VIEW_FIELDS],
  ["OutputMetaResponse", OUTPUT_META_FIELDS],
];

describe("Client contract: OpenAPI schema parity", () => {
  it("fixtures/openapi.json exists", () => {
    expect(existsSync(fixturePath)).toBe(true);
  });

  const schema = loadSchema();

  for (const [schemaName, fieldMap] of SCHEMA_MAP) {
    it(`${schemaName} fields match taxonomy_client_response.ts`, () => {
      const oaFields = schemaKeys(schema, schemaName);
      const tsFields = Object.keys(fieldMap).sort();
      expect(oaFields).toEqual(tsFields);
    });
  }
});
