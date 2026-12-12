/**
 * Unit tests for ClientRender: job start payload dispatch, progress/view
 * querying, output meta mapping, result retrieval, cancellation, retry.
 *
 * AES103 prefix: unit_
 */

import { describe, expect, it, vi } from "vitest";
import { ClientRender } from "../src/capabilities_client_render.js";
import { createMockServer } from "./fixture_client_mock_server.js";
import { ApiTransportError } from "../../shared/src/client/taxonomy_client_error.js";
import type { IClientTransportProtocol } from "../../shared/src/client/contract_client_protocol.js";
import type {
  CancelResponsePayload,
  ListRunsItemResponse,
  OutputMetaResponsePayload,
  ProgressResponsePayload,
  RunHandleResponsePayload,
  RunResultResponsePayload,
  RunViewResponsePayload,
} from "../../shared/src/client/taxonomy_client_response.js";

function createMockTransport(): IClientTransportProtocol & {
  get: ReturnType<typeof vi.fn>;
  post: ReturnType<typeof vi.fn>;
} {
  return {
    get: vi.fn(),
    post: vi.fn(),
  };
}

describe("ClientRender", () => {
  describe("startRender", () => {
    it("POSTs to /renders with request body", async () => {
      const transport = createMockTransport();
      const handle: RunHandleResponsePayload = {
        run_id: "run-1",
        state: "validating",
        input_path: "/test.psd",
      };
      transport.post.mockResolvedValueOnce(handle);
      const render = new ClientRender({ transport });

      const result = await render.startRender({ input_path: "/test.psd" });

      expect(transport.post).toHaveBeenCalledWith(
        { value: "/renders" },
        { input_path: "/test.psd" },
        undefined,
      );
      expect(result).toEqual(handle);
    });

    it("forwards AbortSignal to transport", async () => {
      const transport = createMockTransport();
      transport.post.mockResolvedValueOnce({
        run_id: "run-1",
        state: "validating",
        input_path: "/t.psd",
      });
      const render = new ClientRender({ transport });
      const controller = new AbortController();

      await render.startRender({ input_path: "/t.psd" }, controller.signal);

      const [, , signal] = transport.post.mock.calls[0] as [
        string,
        unknown,
        AbortSignal,
      ];
      expect(signal).toBe(controller.signal);
    });

    it("includes output_path when provided", async () => {
      const transport = createMockTransport();
      transport.post.mockResolvedValueOnce({
        run_id: "run-2",
        state: "validating",
        input_path: "/t.psd",
      });
      const render = new ClientRender({ transport });

      await render.startRender({
        input_path: "/t.psd",
        output_path: "/out.mp4",
      });

      const [, body] = transport.post.mock.calls[0] as [
        string,
        { input_path: string; output_path?: string },
      ];
      expect(body.output_path).toBe("/out.mp4");
    });
  });

  describe("getProgress", () => {
    it("GETs /renders/:run_id/progress", async () => {
      const transport = createMockTransport();
      const progress: ProgressResponsePayload = {
        run_id: "run-1",
        stage: "encoding",
        current: 50,
        total: 100,
        percent: 50,
        message: "Encoding frames",
      };
      transport.get.mockResolvedValueOnce(progress);
      const render = new ClientRender({ transport });

      const result = await render.getProgress("run-1");

      expect(transport.get).toHaveBeenCalledWith(
        { value: "/renders/run-1/progress" },
        undefined,
      );
      expect(result).toEqual(progress);
    });
  });

  describe("getResult", () => {
    it("GETs /renders/:run_id", async () => {
      const transport = createMockTransport();
      const runResult: RunResultResponsePayload = {
        run_id: "run-1",
        state: "completed",
        input_path: "/test.psd",
        video_path: "/out.mp4",
        scripting_manifest_path: null,
        animator_manifest_path: null,
        total_frames: 120,
        fps: 30,
        error: null,
      };
      transport.get.mockResolvedValueOnce(runResult);
      const render = new ClientRender({ transport });

      const result = await render.getResult("run-1");

      expect(transport.get).toHaveBeenCalledWith(
        { value: "/renders/run-1" },
        undefined,
      );
      expect(result).toEqual(runResult);
    });
  });

  describe("getView", () => {
    it("GETs /renders/:run_id/view", async () => {
      const transport = createMockTransport();
      const view: RunViewResponsePayload = {
        run_id: "run-1",
        stage: "compositing",
        progress: 75,
        output_path: null,
        error: null,
      };
      transport.get.mockResolvedValueOnce(view);
      const render = new ClientRender({ transport });

      const result = await render.getView("run-1");

      expect(transport.get).toHaveBeenCalledWith(
        { value: "/renders/run-1/view" },
        undefined,
      );
      expect(result).toEqual(view);
    });
  });

  describe("getOutputMeta", () => {
    it("GETs /renders/:run_id/output/meta", async () => {
      const transport = createMockTransport();
      const meta: OutputMetaResponsePayload = {
        available: true,
        video_path: "/out/render.mp4",
        size_bytes: 2048,
        state: "completed",
      };
      transport.get.mockResolvedValueOnce(meta);
      const render = new ClientRender({ transport });

      const result = await render.getOutputMeta("run-1");

      expect(transport.get).toHaveBeenCalledWith(
        { value: "/renders/run-1/output/meta" },
        undefined,
      );
      expect(result).toEqual(meta);
    });

    it("handles unavailable output", async () => {
      const transport = createMockTransport();
      const meta: OutputMetaResponsePayload = {
        available: false,
        video_path: null,
        size_bytes: null,
        state: "failed",
      };
      transport.get.mockResolvedValueOnce(meta);
      const render = new ClientRender({ transport });

      const result = await render.getOutputMeta("run-1");

      expect(result.available).toBe(false);
      expect(result.video_path).toBeNull();
    });
  });

  describe("cancelRender", () => {
    it("POSTs to /renders/:run_id/cancel", async () => {
      const transport = createMockTransport();
      const cancelResponse: CancelResponsePayload = { cancelled: true };
      transport.post.mockResolvedValueOnce(cancelResponse);
      const render = new ClientRender({ transport });

      const result = await render.cancelRender("run-1");

      expect(transport.post).toHaveBeenCalledWith(
        { value: "/renders/run-1/cancel" },
        undefined,
        undefined,
      );
      expect(result).toEqual({ cancelled: true });
    });

    it("returns cancelled=false for already-completed run", async () => {
      const transport = createMockTransport();
      transport.post.mockResolvedValueOnce({ cancelled: false });
      const render = new ClientRender({ transport });

      const result = await render.cancelRender("run-done");

      expect(result.cancelled).toBe(false);
    });
  });

  describe("retryRender", () => {
    it("POSTs to /renders/:run_id/retry", async () => {
      const transport = createMockTransport();
      const handle: RunHandleResponsePayload = {
        run_id: "run-2",
        state: "validating",
        input_path: "/test.psd",
      };
      transport.post.mockResolvedValueOnce(handle);
      const render = new ClientRender({ transport });

      const result = await render.retryRender("run-1");

      expect(transport.post).toHaveBeenCalledWith(
        { value: "/renders/run-1/retry" },
        undefined,
        undefined,
      );
      expect(result.run_id).toBe("run-2");
    });

    it("forwards AbortSignal to transport", async () => {
      const transport = createMockTransport();
      transport.post.mockResolvedValueOnce({
        run_id: "run-2",
        state: "validating",
        input_path: "/t.psd",
      });
      const render = new ClientRender({ transport });
      const controller = new AbortController();

      await render.retryRender("run-1", controller.signal);

      const [, , signal] = transport.post.mock.calls[0] as [
        string,
        unknown,
        AbortSignal,
      ];
      expect(signal).toBe(controller.signal);
    });
  });

  describe("getOutput", () => {
    it("fetches /renders/:id/output and returns a Blob with correct size", async () => {
      const mock = await createMockServer();
      try {
        const transport = createMockTransport();
        const render = new ClientRender({ transport, baseUrl: mock.baseUrl });
        const blob = await render.getOutput("run-1");
        expect(blob).toBeInstanceOf(Blob);
        expect(blob.type).toBe("video/mp4");
        expect(blob.size).toBe("fake-mp4-bytes".length);
      } finally {
        await mock.close();
      }
    });

    it("throws ApiTransportError with status 404 on non-ok response", async () => {
      // The mock server always returns 200 for /renders/:id/output,
      // so use a stubbed fetch that returns 404 to cover the error path.
      const originalFetch = globalThis.fetch;
      globalThis.fetch = (() =>
        Promise.resolve(
          new Response("not found", { status: 404, statusText: "Not Found" }),
        )) as typeof fetch;
      try {
        const transport = createMockTransport();
        const render = new ClientRender({
          transport,
          baseUrl: "http://127.0.0.1:1/api",
        });
        let caught: unknown;
        try {
          await render.getOutput("nonexistent");
        } catch (e) {
          caught = e;
        }
        expect(caught).toBeInstanceOf(ApiTransportError);
        expect((caught as ApiTransportError).status?.value).toBe(404);
        expect((caught as ApiTransportError).retryable.value).toBe(false);
      } finally {
        globalThis.fetch = originalFetch;
      }
    });

    it("throws ApiTransportError with retryable=true on 409 ACTIVE_JOB_CONFLICT", async () => {
      const originalFetch = globalThis.fetch;
      globalThis.fetch = (() =>
        Promise.resolve(
          new Response(
            JSON.stringify({
              error: {
                code: "ACTIVE_JOB_CONFLICT",
                message: "Job already active",
              },
            }),
            {
              status: 409,
              statusText: "Conflict",
              headers: { "Content-Type": "application/json" },
            },
          ),
        )) as typeof fetch;
      try {
        const transport = createMockTransport();
        const render = new ClientRender({
          transport,
          baseUrl: "http://127.0.0.1:1/api",
        });
        let caught: unknown;
        try {
          await render.getOutput("active-run");
        } catch (e) {
          caught = e;
        }
        expect(caught).toBeInstanceOf(ApiTransportError);
        expect((caught as ApiTransportError).status?.value).toBe(409);
        expect((caught as ApiTransportError).retryable.value).toBe(true);
        expect((caught as ApiTransportError).code?.value).toBe(
          "ACTIVE_JOB_CONFLICT",
        );
      } finally {
        globalThis.fetch = originalFetch;
      }
    });

    it("forwards AbortSignal to fetch", async () => {
      const originalFetch = globalThis.fetch;
      const fetchSpy = vi.fn().mockResolvedValue(
        new Response("x", {
          status: 200,
          headers: { "Content-Type": "video/mp4" },
        }),
      );
      globalThis.fetch = fetchSpy as unknown as typeof fetch;
      try {
        const transport = createMockTransport();
        const render = new ClientRender({
          transport,
          baseUrl: "http://127.0.0.1:1/api",
        });
        const controller = new AbortController();
        await render.getOutput("run-1", controller.signal);
        const [, init] = fetchSpy.mock.calls[0] as [string, RequestInit];
        expect(init.signal).toBe(controller.signal);
      } finally {
        globalThis.fetch = originalFetch;
      }
    });
  });

  describe("listCompletedRuns", () => {
    it("GETs /renders and returns the parsed items array", async () => {
      const transport = createMockTransport();
      const body: { items: ListRunsItemResponse[] } = {
        items: [
          {
            run_id: "run-completed-1",
            state: "completed",
            input_path: "design.psd",
            duration_s: 12.5,
          },
          {
            run_id: "run-failed-1",
            state: "failed",
            input_path: "broken.psd",
            duration_s: 3.0,
          },
        ],
      };
      transport.get.mockResolvedValueOnce(body);
      const render = new ClientRender({ transport });

      const result = await render.listCompletedRuns();

      expect(transport.get).toHaveBeenCalledWith(
        { value: "/renders" },
        undefined,
      );
      expect(result).toEqual(body.items);
      expect(result.length).toBe(2);
      expect(result[0]!.run_id).toBe("run-completed-1");
    });

    it("forwards AbortSignal", async () => {
      const transport = createMockTransport();
      transport.get.mockResolvedValueOnce({ items: [] });
      const render = new ClientRender({ transport });
      const controller = new AbortController();

      await render.listCompletedRuns(controller.signal);

      const [, signal] = transport.get.mock.calls[0] as [string, AbortSignal];
      expect(signal).toBe(controller.signal);
    });
  });
});
