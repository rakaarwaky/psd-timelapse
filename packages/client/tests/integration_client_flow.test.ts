// @vitest-environment node
/**
 * Integration tests for the client transport layer: end-to-end
 * flows using a mock HTTP server on an ephemeral port.
 *
 * AES103 prefix: integration_
 */

import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { createClientAggregate } from "../src/root_client_container.js";
import { createMockServer, resetRuns, type MockServerHandle } from "./fixture_client_mock_server.js";
import { ApiTransportError } from "../../shared/src/client/taxonomy_client_error.js";
import type { IClientAggregate } from "../../shared/src/client/contract_client_aggregate.js";

function waitMicrotask(): Promise<void> {
  return new Promise((resolve) => {
    setTimeout(resolve, 20);
  });
}

describe("Client integration: end-to-end flows", () => {
  let server: MockServerHandle;
  let aggregate: IClientAggregate;

  beforeAll(async () => {
    server = await createMockServer();
    aggregate = createClientAggregate({ baseUrl: server.baseUrl });
  });

  afterAll(async () => {
    await server.close();
  });

  beforeEach(() => {
    resetRuns();
  });

  describe("startRender → watchProgress → fetchResult", () => {
    it("executes full render lifecycle: start, watch SSE stream, fetch output meta", async () => {
      const handle = await aggregate.startRender("/test.psd");
      expect(handle.runId).toBeDefined();
      expect(handle.state?.value).toBe("validating");
      expect(handle.inputPath?.value).toBe("/test.psd");

      // Watch progress via SSE
      const statuses: string[] = [];
      const states: Array<{ stage: string; terminal: boolean }> = [];
      const progressEvents: Array<{ stage: string; percent: number }> = [];
      let completedMeta: { available: boolean; video_path: string | null; state: string } | null = null;

      const unsub = aggregate.watchProgress(
        handle.runId,
        (s) => statuses.push(s),
        (s) => states.push(s),
        (p) => progressEvents.push({ stage: p.stage, percent: p.percent }),
        (m) => { completedMeta = m; },
        () => {},
      );

      // Wait for stream to process all frames
      await waitMicrotask();
      unsub();

      expect(statuses).toContain("connecting");
      expect(statuses).toContain("open");
      expect(statuses).toContain("closed");

      expect(states.length).toBeGreaterThan(0);
      expect(states.some((s) => s.stage === "validating" && !s.terminal)).toBe(true);
      expect(states.some((s) => s.terminal)).toBe(true);

      expect(progressEvents.length).toBeGreaterThanOrEqual(2);
      expect(progressEvents.some((p) => p.percent === 50)).toBe(true);
      expect(progressEvents.some((p) => p.percent === 90)).toBe(true);

      expect(completedMeta).not.toBeNull();
      expect((completedMeta as unknown as { available: boolean; video_path: string | null; state: string }).available).toBe(true);

      // Fetch result
      const result = await aggregate.fetchResult(handle.runId);
      expect(result.available).toBe(true);
      expect(result.state).toBe("completed");
      expect(result.video_path).toBeDefined();
    });
  });

  describe("checkProgress polling fallback", () => {
    it("queries progress via GET /renders/:run_id/view", async () => {
      const handle = await aggregate.startRender("/poll-test.psd");

      const progress = await aggregate.checkProgress(handle.runId);

      expect(progress.run_id).toBe(handle.runId?.value);
      expect(progress.stage).toBeDefined();
      expect(progress.percent).toBeGreaterThanOrEqual(0);
    });
  });

  describe("cancel", () => {
    it("cancels an active run and returns true", async () => {
      const handle = await aggregate.startRender("/cancel-test.psd");

      const cancelled = await aggregate.cancel(handle.runId);

      expect(cancelled).toBe(true);
    });
  });

  describe("retry", () => {
    it("retries a terminal run and returns a new handle", async () => {
      // Start and complete a run first
      const handle = await aggregate.startRender("/retry-test.psd");

      // Wait for the SSE stream to complete the run
      const unsub = aggregate.watchProgress(
        handle.runId,
        () => {},
        () => {},
        () => {},
        () => {},
        () => {},
      );
      await waitMicrotask();
      unsub();

      // Now retry
      const retryHandle = await aggregate.retry(handle.runId);

      expect(retryHandle.runId).not.toBe(handle.runId?.value);
      expect(retryHandle.state?.value).toBe("validating");
      expect(retryHandle.inputPath?.value).toBe("/retry-test.psd");
    });
  });

  describe("listCompletedRuns", () => {
    it("fetches GET /renders and returns the items array from the live server", async () => {
      const runs = await aggregate.listCompletedRuns();
      expect(runs.length).toBe(2);
      expect(runs[0]!.runId).toBe("run-completed-1");
      expect(runs[0]!.state).toBe("completed");
      expect(runs[0]!.inputPath).toBe("design.psd");
      expect(runs[0]!.durationSeconds).toBe(12.5);
      expect(runs[1]!.runId).toBe("run-failed-1");
      expect(runs[1]!.state).toBe("failed");
    });
  });

  describe("error path: non-2xx before stream", () => {
    it("invokes onError with ApiTransportError when run does not exist", async () => {
      const statuses: string[] = [];
      const errors: Error[] = [];

      aggregate.watchProgress(
        "nonexistent-run",
        (s) => statuses.push(s),
        () => {},
        () => {},
        () => {},
        (e) => errors.push(e),
      );

      await waitMicrotask();

      expect(errors).toHaveLength(1);
      expect(errors[0]).toBeInstanceOf(ApiTransportError);
      expect((errors[0] as ApiTransportError).status?.value).toBe(404);
      expect(statuses).toContain("connecting");
      expect(statuses).toContain("open");
      expect(statuses).toContain("error");
    });
  });
});