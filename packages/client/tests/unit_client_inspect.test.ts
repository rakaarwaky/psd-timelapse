/**
 * Unit tests for ClientInspect: input path validation, delegation to
 * transport, LayerBoundsVO passthrough.
 *
 * AES103 prefix: unit_
 */

import { describe, expect, it, vi } from "vitest";
import { ClientInspect } from "../src/capabilities_client_inspect.js";
import { ClientError } from "../../shared/src/client/taxonomy_client_error.js";
import type { IClientTransportProtocol } from "../../shared/src/client/contract_client_protocol.js";
import type { InspectResponsePayload } from "../../shared/src/client/taxonomy_client_response.js";
import { ROUTE_INSPECT } from "../../shared/src/client/taxonomy_client_constant.js";

function createMockTransport(): IClientTransportProtocol & {
  get: ReturnType<typeof vi.fn>;
  post: ReturnType<typeof vi.fn>;
} {
  return {
    get: vi.fn(),
    post: vi.fn(),
  };
}

const FIXTURE_RESPONSE: InspectResponsePayload = {
  valid: true,
  summary: { width: 1920, height: 1080 },
  layer_count: 3,
  layers: [
    {
      name: "Background",
      classification: "background",
      reveal_style: "cut",
      bounds: { x: 0, y: 0, width: 1920, height: 1080 },
      visible: true,
    },
    {
      name: "Subject",
      classification: "subject",
      reveal_style: "fade",
      bounds: { x: 100, y: 200, width: 800, height: 600 },
      visible: true,
    },
    {
      name: "Overlay",
      classification: "overlay",
      reveal_style: "slide",
      bounds: { x: 50, y: 50, width: 400, height: 300 },
      visible: false,
    },
  ],
};

describe("ClientInspect", () => {
  describe("input path validation", () => {
    it("throws ClientError when input_path is empty", async () => {
      const transport = createMockTransport();
      const inspect = new ClientInspect({ transport });

      await expect(inspect.inspectPsd({ input_path: "" })).rejects.toThrow(
        ClientError,
      );

      expect(transport.post).not.toHaveBeenCalled();
    });

    it("throws ClientError when input_path is whitespace-only", async () => {
      const transport = createMockTransport();
      const inspect = new ClientInspect({ transport });

      await expect(inspect.inspectPsd({ input_path: "   " })).rejects.toThrow(
        ClientError,
      );

      expect(transport.post).not.toHaveBeenCalled();
    });

    it("throws ClientError with INVALID_INPUT code and retryable=false", async () => {
      const transport = createMockTransport();
      const inspect = new ClientInspect({ transport });

      const err = (await inspect
        .inspectPsd({ input_path: "" })
        .catch((e: unknown) => e)) as ClientError;
      expect(err.code?.value).toBe("INVALID_INPUT");
      expect(err.retryable.value).toBe(false);
    });
  });

  describe("delegation to transport", () => {
    it("POSTs to ROUTE_INSPECT with the request body", async () => {
      const transport = createMockTransport();
      transport.post.mockResolvedValueOnce(FIXTURE_RESPONSE);
      const inspect = new ClientInspect({ transport });

      await inspect.inspectPsd({ input_path: "/test.psd" });

      expect(transport.post).toHaveBeenCalledOnce();
      expect(transport.post).toHaveBeenCalledWith(
        { value: ROUTE_INSPECT },
        { input_path: "/test.psd" },
        undefined,
      );
    });

    it("forwards AbortSignal to transport", async () => {
      const transport = createMockTransport();
      transport.post.mockResolvedValueOnce(FIXTURE_RESPONSE);
      const inspect = new ClientInspect({ transport });
      const controller = new AbortController();

      await inspect.inspectPsd({ input_path: "/test.psd" }, controller.signal);

      const [, , signal] = transport.post.mock.calls[0] as [
        string,
        unknown,
        AbortSignal,
      ];
      expect(signal).toBe(controller.signal);
    });

    it("returns the response payload from transport", async () => {
      const transport = createMockTransport();
      transport.post.mockResolvedValueOnce(FIXTURE_RESPONSE);
      const inspect = new ClientInspect({ transport });

      const result = await inspect.inspectPsd({ input_path: "/test.psd" });

      expect(result).toEqual(FIXTURE_RESPONSE);
    });
  });

  describe("LayerBoundsVO passthrough", () => {
    it("preserves bounds x, y, width, height unchanged", async () => {
      const transport = createMockTransport();
      transport.post.mockResolvedValueOnce(FIXTURE_RESPONSE);
      const inspect = new ClientInspect({ transport });

      const result = await inspect.inspectPsd({ input_path: "/test.psd" });

      expect(result.layers[0]!.bounds).toEqual({
        x: 0,
        y: 0,
        width: 1920,
        height: 1080,
      });
      expect(result.layers[1]!.bounds).toEqual({
        x: 100,
        y: 200,
        width: 800,
        height: 600,
      });
      expect(result.layers[2]!.bounds).toEqual({
        x: 50,
        y: 50,
        width: 400,
        height: 300,
      });
    });

    it("handles response with empty layers array", async () => {
      const transport = createMockTransport();
      const emptyResponse: InspectResponsePayload = {
        valid: true,
        summary: {},
        layer_count: 0,
        layers: [],
      };
      transport.post.mockResolvedValueOnce(emptyResponse);
      const inspect = new ClientInspect({ transport });

      const result = await inspect.inspectPsd({ input_path: "/empty.psd" });

      expect(result.layers).toEqual([]);
      expect(result.layer_count).toBe(0);
    });
  });
});
