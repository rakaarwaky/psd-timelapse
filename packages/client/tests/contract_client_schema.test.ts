/**
 * Schema-pinning contract test: every field declared in the client
 * taxonomy_client_response.ts and taxonomy_client_request.ts interfaces
 * must exist in the live OpenAPI snapshot produced by dump_openapi.py.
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
import { beforeAll, describe, expect, it } from "vitest";

import type {
  InspectInputRequest,
  StartRenderRequest,
} from "../../shared/src/client/taxonomy_client_request.js";
import type {
  CancelResponsePayload,
  ConfigResponsePayload,
  HealthResponsePayload,
  InspectResponsePayload,
  ListRunsItemResponse,
  RunHandleResponsePayload,
  ProgressResponsePayload,
  RunResultResponsePayload,
  RunViewResponsePayload,
  OutputMetaResponsePayload,
  LayerPayload,
  RunErrorDetailPayload,
} from "../../shared/src/client/taxonomy_client_response.js";
import {
  ROUTE_CONFIG,
  ROUTE_HEALTH,
  ROUTE_INSPECT,
  ROUTE_OUTPUT,
  ROUTE_OUTPUT_META,
  ROUTE_RENDER_CANCEL,
  ROUTE_RENDER_DETAIL,
  ROUTE_RENDER_EVENTS,
  ROUTE_RENDER_PROGRESS,
  ROUTE_RENDER_RETRY,
  ROUTE_RENDER_VIEW,
  ROUTE_RENDERS,
  ROUTE_UPLOAD,
} from "../../shared/src/client/taxonomy_client_constant.js";

const here = dirname(fileURLToPath(import.meta.url));
const fixturePath = join(here, "../../../fixtures/openapi.json");

interface OpenApiSchema {
  paths: Record<string, unknown>;
  components: {
    schemas: Record<
      string,
      {
        properties?: Record<
          string,
          {
            type?: string;
            additionalProperties?: unknown;
            anyOf?: unknown[];
            items?: { $ref?: string };
          }
        >;
        required?: string[];
      }
    >;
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

const LIST_RUNS_ITEM_FIELDS: Record<keyof ListRunsItemResponse, true> = {
  run_id: true,
  state: true,
  input_path: true,
  duration_s: true,
};

const INSPECT_REQUEST_FIELDS: Record<keyof InspectInputRequest, true> = {
  input_path: true,
};

const START_RENDER_REQUEST_FIELDS: Record<keyof StartRenderRequest, true> = {
  input_path: true,
  output_path: true,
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
  ["ListRunsItemResponse", LIST_RUNS_ITEM_FIELDS],
  ["InspectRequest", INSPECT_REQUEST_FIELDS],
  ["StartRenderRequest", START_RENDER_REQUEST_FIELDS],
];

const ALL_CLIENT_ROUTES = [
  ROUTE_HEALTH,
  ROUTE_CONFIG,
  ROUTE_INSPECT,
  ROUTE_UPLOAD,
  ROUTE_RENDERS,
  ROUTE_RENDER_DETAIL,
  ROUTE_RENDER_PROGRESS,
  ROUTE_RENDER_CANCEL,
  ROUTE_RENDER_RETRY,
  ROUTE_RENDER_EVENTS,
  ROUTE_RENDER_VIEW,
  ROUTE_OUTPUT,
  ROUTE_OUTPUT_META,
];

describe("Client contract: OpenAPI schema parity", () => {
  let schema: OpenApiSchema;

  beforeAll(() => {
    expect(existsSync(fixturePath)).toBe(true);
    schema = loadSchema();
  });

  for (const [schemaName, fieldMap] of SCHEMA_MAP) {
    it(`${schemaName} fields match TypeScript interface definitions`, () => {
      const oaFields = schemaKeys(schema, schemaName);
      const tsFields = Object.keys(fieldMap).sort();
      expect(oaFields).toEqual(tsFields);
    });
  }

  it("validates nested types and nullability constraints", () => {
    // InspectLayerResponse.bounds is an object with number values
    const boundsProp =
      schema.components.schemas.InspectLayerResponse?.properties?.bounds;
    expect(boundsProp?.type).toBe("object");
    expect(boundsProp?.additionalProperties).toEqual({ type: "number" });

    // InspectResponse.layers items reference InspectLayerResponse
    const layersProp =
      schema.components.schemas.InspectResponse?.properties?.layers;
    expect(layersProp?.type).toBe("array");
    expect(layersProp?.items?.$ref).toBe(
      "#/components/schemas/InspectLayerResponse",
    );

    // RunResultResponse nullable and referenced fields
    const errorProp =
      schema.components.schemas.RunResultResponse?.properties?.error;
    expect(errorProp?.anyOf).toEqual([
      { $ref: "#/components/schemas/RunErrorDetail" },
      { type: "null" },
    ]);

    const videoPathProp =
      schema.components.schemas.RunResultResponse?.properties?.video_path;
    expect(videoPathProp?.anyOf).toEqual([
      { type: "string" },
      { type: "null" },
    ]);
  });

  it("validates 1:1 coverage between client route constants and OpenAPI paths", () => {
    const convertedClientRoutes = ALL_CLIENT_ROUTES.map(
      (route) => `/api${route.replace(/:([a-zA-Z0-9_]+)/g, "{$1}")}`,
    ).sort();

    const openApiPaths = Object.keys(schema.paths).sort();
    expect(convertedClientRoutes).toEqual(openApiPaths);
  });
});
