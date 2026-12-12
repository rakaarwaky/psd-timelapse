/**
 * Unit tests for ClientSystem: /health and /config response mapping
 * and degraded service states.
 *
 * AES103 prefix: unit_
 */

import { describe, expect, it, vi } from "vitest";
import { ClientSystem } from "../src/capabilities_client_system.js";
import type { IClientTransportProtocol } from "../../shared/src/client/contract_client_protocol.js";
import type {
  ConfigResponsePayload,
  HealthResponsePayload,
} from "../../shared/src/client/taxonomy_client_response.js";
import {
  ROUTE_CONFIG,
  ROUTE_HEALTH,
} from "../../shared/src/client/taxonomy_client_constant.js";

function createMockTransport(): IClientTransportProtocol & {
  get: ReturnType<typeof vi.fn>;
  post: ReturnType<typeof vi.fn>;
} {
  return {
    get: vi.fn(),
    post: vi.fn(),
  };
}

describe("ClientSystem", () => {
  describe("getHealth", () => {
    it("GETs /health via transport", async () => {
      const transport = createMockTransport();
      const healthResponse: HealthResponsePayload = {
        status: "ok",
        state: "idle",
      };
      transport.get.mockResolvedValueOnce(healthResponse);
      const system = new ClientSystem({ transport });

      const result = await system.getHealth();

      expect(transport.get).toHaveBeenCalledWith(
        { value: ROUTE_HEALTH },
        undefined,
      );
      expect(result).toEqual({ status: "ok", state: "idle" });
    });

    it("forwards AbortSignal to transport", async () => {
      const transport = createMockTransport();
      transport.get.mockResolvedValueOnce({ status: "ok", state: "idle" });
      const system = new ClientSystem({ transport });
      const controller = new AbortController();

      await system.getHealth(controller.signal);

      const [, signal] = transport.get.mock.calls[0] as [string, AbortSignal];
      expect(signal).toBe(controller.signal);
    });

    it("returns degraded service state", async () => {
      const transport = createMockTransport();
      const degradedResponse: HealthResponsePayload = {
        status: "degraded",
        state: "rendering",
      };
      transport.get.mockResolvedValueOnce(degradedResponse);
      const system = new ClientSystem({ transport });

      const result = await system.getHealth();

      expect(result.status).toBe("degraded");
      expect(result.state).toBe("rendering");
    });
  });

  describe("getConfig", () => {
    it("GETs /config via transport", async () => {
      const transport = createMockTransport();
      const configResponse: ConfigResponsePayload = {
        width: 1920,
        height: 1080,
        fps: 30,
        codec: "libx264",
        crf: 23,
        preset: "medium",
        pixel_format: "yuv420p",
        output_dir: "/output",
        workspace_dir: "/workspace",
        cleanup_on_failure: true,
      };
      transport.get.mockResolvedValueOnce(configResponse);
      const system = new ClientSystem({ transport });

      const result = await system.getConfig();

      expect(transport.get).toHaveBeenCalledWith(
        { value: ROUTE_CONFIG },
        undefined,
      );
      expect(result).toEqual(configResponse);
    });

    it("forwards AbortSignal to transport", async () => {
      const transport = createMockTransport();
      transport.get.mockResolvedValueOnce({
        width: 1920,
        height: 1080,
        fps: 30,
        codec: "libx264",
        crf: 23,
        preset: "medium",
        pixel_format: "yuv420p",
        output_dir: "/out",
        workspace_dir: "/ws",
        cleanup_on_failure: false,
      });
      const system = new ClientSystem({ transport });
      const controller = new AbortController();

      await system.getConfig(controller.signal);

      const [, signal] = transport.get.mock.calls[0] as [string, AbortSignal];
      expect(signal).toBe(controller.signal);
    });

    it("returns all config fields", async () => {
      const transport = createMockTransport();
      transport.get.mockResolvedValueOnce({
        width: 3840,
        height: 2160,
        fps: 60,
        codec: "libx265",
        crf: 18,
        preset: "slow",
        pixel_format: "yuv444p",
        output_dir: "/custom/output",
        workspace_dir: "/custom/workspace",
        cleanup_on_failure: false,
      });
      const system = new ClientSystem({ transport });

      const result = await system.getConfig();

      expect(result.width).toBe(3840);
      expect(result.height).toBe(2160);
      expect(result.fps).toBe(60);
      expect(result.codec).toBe("libx265");
      expect(result.crf).toBe(18);
      expect(result.preset).toBe("slow");
      expect(result.pixel_format).toBe("yuv444p");
      expect(result.output_dir).toBe("/custom/output");
      expect(result.workspace_dir).toBe("/custom/workspace");
      expect(result.cleanup_on_failure).toBe(false);
    });
  });
});
