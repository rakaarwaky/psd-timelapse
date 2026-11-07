/**
 * API client contract tests against the reconciled route table.
 * AC-006 (error envelope parsing incl. unknown codes), AC-008 (no auth),
 * AC-009 (every call goes to /api/* on the configured base — the dashboard
 * never touches pipeline internals).
 */

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { FIXTURES, MockApi, down, envelope, ok } from "../../tests/fixture_test_api";

let api: MockApi;

beforeEach(() => {
  api = new MockApi();
  vi.stubGlobal("fetch", api.fetch);
});

afterEach(() => {
  vi.unstubAllGlobals();
});

async function loadClient() {
  return await import("../../client/src/capabilities_shell_api_client");
}

interface ApiErrorLike {
  code: string;
  message: string;
  stage: string;
  status: number;
}

/** Expect a rejection; return the error shaped like ApiError. */
async function failure(promise: Promise<unknown>): Promise<ApiErrorLike> {
  return promise.then(
    () => {
      throw new Error("expected the call to fail");
    },
    (e) => e as ApiErrorLike,
  );
}

describe("route table", () => {
  it("GETs /api/health and /api/config (FR-001, FR-003 routes)", async () => {
    const { api: client } = await loadClient();
    api.on("GET /api/health", ok(FIXTURES.health("idle")));
    api.on("GET /api/config", ok(FIXTURES.config));
    await expect(client.health()).resolves.toEqual({ status: "ok", state: "idle" });
    await expect(client.config()).resolves.toMatchObject({ width: 1080, fps: 30, crf: 18 });
    expect(api.calls.map((c) => c.key)).toEqual(["GET /api/health", "GET /api/config"]);
  });

  it("POSTs /api/inspect with {input_path} (P1-01 route)", async () => {
    const { api: client } = await loadClient();
    api.on("POST /api/inspect", ok(FIXTURES.inspectOk));
    const res = await client.inspect("/data/input/art.psd");
    expect(api.calls[0]).toMatchObject({
      key: "POST /api/inspect",
      body: { input_path: "/data/input/art.psd" },
    });
    expect(res.valid).toBe(true);
    expect(res.layers).toHaveLength(3);
  });

  it("normalizes partial inspect payloads (layers as strings, missing counts)", async () => {
    const { api: client } = await loadClient();
    api.on("POST /api/inspect", ok({ layers: ["a", { name: "b" }] }));
    const res = await client.inspect("/x.psd");
    expect(res.valid).toBe(true);
    expect(res.layer_count).toBe(2);
    expect(res.layers.map((l: { name?: string }) => l.name)).toEqual(["a", "b"]);
  });

  it("POSTs /api/renders with optional output_path and returns the run_id (FR-004)", async () => {
    const { api: client } = await loadClient();
    api.on("POST /api/renders", ok(FIXTURES.handle("r1")));
    const handle = await client.startRender("/in.psd");
    expect(api.calls[0].body).toEqual({ input_path: "/in.psd" });
    await client.startRender("/in.psd", "/out.mp4");
    expect(api.calls[1].body).toEqual({ input_path: "/in.psd", output_path: "/out.mp4" });
    expect(handle.run_id).toBe("r1");
  });

  it("uses progress/result/cancel/retry/output-meta routes with encoded run ids (FR-005..FR-009)", async () => {
    const { api: client } = await loadClient();
    const id = "a b/c";
    api.on("GET /api/renders/a%20b%2Fc/progress", ok(FIXTURES.progress(id)));
    api.on("GET /api/renders/a%20b%2Fc", ok(FIXTURES.resultCompleted(id)));
    api.on("POST /api/renders/a%20b%2Fc/cancel", ok({ cancelled: true }));
    api.on("POST /api/renders/a%20b%2Fc/retry", ok(FIXTURES.handle("r2")));
    api.on("GET /api/renders/a%20b%2Fc/output/meta", ok(FIXTURES.metaAvailable));
    await client.progress(id);
    await client.result(id);
    await expect(client.cancel(id)).resolves.toEqual({ cancelled: true });
    await client.retry(id);
    await expect(client.outputMeta(id)).resolves.toMatchObject({ available: true });
    expect(api.calls.map((c) => c.key)).toEqual([
      "GET /api/renders/a%20b%2Fc/progress",
      "GET /api/renders/a%20b%2Fc",
      "POST /api/renders/a%20b%2Fc/cancel",
      "POST /api/renders/a%20b%2Fc/retry",
      "GET /api/renders/a%20b%2Fc/output/meta",
    ]);
  });

  it("builds the download URL from the base (AC-007)", async () => {
    const { outputUrl } = await loadClient();
    expect(outputUrl("r1")).toBe("http://127.0.0.1:8000/api/renders/r1/output");
  });
});

describe("error envelope parsing (AC-006)", () => {
  it("surfaces code, message and stage from {error:{...}} on 409", async () => {
    const { api: client, ApiError } = await loadClient();
    api.on("POST /api/renders", FIXTURES.conflict);
    const err = await failure(client.startRender("/in.psd"));
    expect(err).toBeInstanceOf(ApiError);
    expect(err.status).toBe(409);
    expect(err.code).toBe("ACTIVE_JOB_CONFLICT");
    expect(err.message).toBe("A render is already active.");
    expect(err.stage).toBe("start");
  });

  it("renders unknown codes raw with their status", async () => {
    const { api: client } = await loadClient();
    api.on("POST /api/inspect", envelope(422, "TOTALLY_UNKNOWN_CODE", "weird", "validating"));
    const err = await failure(client.inspect("/x"));
    expect(err.code).toBe("TOTALLY_UNKNOWN_CODE");
    expect(err.message).toBe("weird");
  });

  it("never yields a blank code or message", async () => {
    const { api: client } = await loadClient();
    api.on("GET /api/config", envelope(500, "", "", ""));
    const err = await failure(client.config());
    expect(err.code).toBe("HTTP_500");
    expect(err.message).not.toBe("");
  });

  it("falls back to detail-style and text bodies", async () => {
    const { api: client } = await loadClient();
    api.on("GET /api/renders/r1", { status: 404, body: { detail: "Run result not available" } });
    const notFound = await failure(client.result("r1"));
    expect(notFound.code).toBe("HTTP_404");
    expect(notFound.message).toBe("Run result not available");

    api.on("GET /api/health", { status: 502, body: "upstream exploded" });
    const textErr = await failure(client.health());
    expect(textErr.code).toBe("HTTP_502");
    expect(textErr.message).toBe("upstream exploded");
  });

  it("maps transport failure to API_UNREACHABLE (FR-001)", async () => {
    const { api: client } = await loadClient();
    api.on("GET /api/health", down());
    const err = await failure(client.health());
    expect(err.code).toBe("API_UNREACHABLE");
    expect(err.status).toBe(0);
  });

  it("treats an unusable 2xx JSON body as INVALID_RESPONSE", async () => {
    const { api: client } = await loadClient();
    api.on("GET /api/config", { status: 200, badJson: true });
    const err = await failure(client.config());
    expect(err.code).toBe("INVALID_RESPONSE");
    expect(err.message).toContain("/api/config");
  });
});

describe("base URL configuration", () => {
  it("defaults to http://127.0.0.1:8000 (FR-001 config)", async () => {
    const { API_BASE } = await loadClient();
    expect(API_BASE).toBe("http://127.0.0.1:8000");
  });

  it("honors VITE_API_BASE and trims trailing slashes", async () => {
    vi.resetModules();
    vi.stubEnv("VITE_API_BASE", "http://127.0.0.1:9999/");
    try {
      const mod = await import("../../client/src/capabilities_shell_api_client");
      expect(mod.API_BASE).toBe("http://127.0.0.1:9999");
    } finally {
      vi.unstubAllEnvs();
      vi.resetModules();
    }
  });
});
