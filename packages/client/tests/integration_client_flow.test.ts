// @vitest-environment node
/**
 * Integration tests for the client transport layer: end-to-end
 * flows using a mock HTTP server on an ephemeral port.
 *
 * AES103 prefix: integration_
 */

import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { createClientAggregate } from "../src/root_client_container.js";
import {
  createMockServer,
  resetRuns,
  type MockServerHandle,
} from "./fixture_client_mock_server.js";
import { ApiTransportError } from "../../shared/src/client/taxonomy_client_error.js";
import type { IClientAggregate } from "../../shared/src/client/contract_client_aggregate.js";

function waitMicrotask(): Promise<void> {
  return new Promise((resolve) => {
    setTimeout(resolve, 20);
  });
}

/**
 * Poll until `predicate` returns true or the deadline elapses.
 *
 * Used in place of a fixed timer to let the SSE terminal-frame path
 * (onComplete → getOutputMeta → onStatus("closed")) fully resolve before
 * the test asserts. On a loaded CI runner the async getOutputMeta round-trip
 * may exceed a fixed wait; this helper tolerates that.
 */
function waitFor(predicate: () => boolean, timeoutMs = 5000): Promise<boolean> {
  return new Promise((resolve) => {
    const deadline = Date.now() + timeoutMs;
    const tick = (): void => {
      if (predicate()) {
        resolve(true);
        return;
      }
      if (Date.now() >= deadline) {
        resolve(false);
        return;
      }
      setTimeout(tick, 10);
    };
    tick();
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
      const handle = await aggregate.execute({
        operation: "start_render",
        inputPath: { value: "/test.psd" },
      });
      expect(handle.handle!.runId).toBeDefined();
      expect(handle.handle!.state).toBe("validating");
      expect(handle.handle!.inputPath?.value).toBe("/test.psd");

      // Watch progress via SSE
      const statuses: string[] = [];
      const states: Array<{ stage: string; terminal: boolean }> = [];
      const progressEvents: Array<{ stage: string; percent: number }> = [];
      let completedMeta: {
        available: boolean;
        video_path: string | null;
        state: string;
      } | null = null;

      const unsub = await aggregate.execute({
        operation: "watch_progress",
        runId: handle.handle!.runId,
        onStatus: (s) => statuses.push(s),
        onState: (s) => states.push(s),
        onProgress: (p) =>
          progressEvents.push({ stage: p.stage, percent: p.percent }),
        onComplete: (m) => {
          completedMeta = m;
        },
        onError: () => {},
      });
      // Wait until the SSE terminal-frame path has resolved (onComplete →
      // getOutputMeta → onStatus("closed")) before unsubscribing. A fixed
      // timer races the async getOutputMeta round-trip on a loaded CI runner.
      const closedSeen = await waitFor(() => statuses.includes("closed"));
      unsub.unsubscribe?.();
      expect(closedSeen).toBe(true);

      expect(statuses).toContain("connecting");
      expect(statuses).toContain("open");
      expect(statuses).toContain("closed");

      expect(states.length).toBeGreaterThan(0);
      expect(states.some((s) => s.stage === "validating" && !s.terminal)).toBe(
        true,
      );
      expect(states.some((s) => s.terminal)).toBe(true);

      expect(progressEvents.length).toBeGreaterThanOrEqual(2);
      expect(progressEvents.some((p) => p.percent === 50)).toBe(true);
      expect(progressEvents.some((p) => p.percent === 90)).toBe(true);

      expect(completedMeta).not.toBeNull();
      expect(
        (
          completedMeta as unknown as {
            available: boolean;
            video_path: string | null;
            state: string;
          }
        ).available,
      ).toBe(true);

      // Fetch result
      const result = await aggregate.execute({
        operation: "fetch_result",
        runId: handle.handle!.runId,
      });
      expect(result.outputMeta!.available).toBe(true);
      expect(result.outputMeta!.state).toBe("completed");
      expect(result.outputMeta!.video_path).toBeDefined();
    });
  });

  describe("checkProgress polling fallback", () => {
    it("queries progress via GET /renders/:run_id/view", async () => {
      const handle = await aggregate.execute({
        operation: "start_render",
        inputPath: { value: "/poll-test.psd" },
      });

      const progress = await aggregate.execute({
        operation: "check_progress",
        runId: handle.handle!.runId,
      });

      expect(progress.progress!.run_id).toBe(handle.handle!.runId?.value);
      expect(progress.progress!.stage).toBeDefined();
      expect(progress.progress!.percent).toBeGreaterThanOrEqual(0);
    });
  });

  describe("cancel", () => {
    it("cancels an active run and returns true", async () => {
      const handle = await aggregate.execute({
        operation: "start_render",
        inputPath: { value: "/cancel-test.psd" },
      });

      const cancelled = await aggregate.execute({
        operation: "cancel",
        runId: handle.handle!.runId,
      });

      expect(cancelled.cancelled!.value).toBe(true);
    });
  });

  describe("retry", () => {
    it("retries a terminal run and returns a new handle", async () => {
      // Start and complete a run first
      const handle = await aggregate.execute({
        operation: "start_render",
        inputPath: { value: "/retry-test.psd" },
      });

      // Wait for the SSE stream to complete the run
      const unsub = await aggregate.execute({
        operation: "watch_progress",
        runId: handle.handle!.runId,
        onStatus: () => {},
        onState: () => {},
        onProgress: () => {},
        onComplete: () => {},
        onError: () => {},
      });
      await waitMicrotask();
      unsub.unsubscribe?.();

      // Now retry
      const retryHandle = await aggregate.execute({
        operation: "retry",
        runId: handle.handle!.runId,
      });

      expect(retryHandle.handle!.runId.value).not.toBe(
        handle.handle!.runId.value,
      );
      expect(retryHandle.handle!.state).toBe("validating");
      expect(retryHandle.handle!.inputPath?.value).toBe("/retry-test.psd");
    });
  });

  describe("listCompletedRuns", () => {
    it("fetches GET /renders and returns the items array from the live server", async () => {
      const runs = await aggregate.execute({
        operation: "list_completed_runs",
      });
      expect(runs.completedRuns!.length).toBe(2);
      expect(runs.completedRuns![0]!.runId).toBe("run-completed-1");
      expect(runs.completedRuns![0]!.state).toBe("completed");
      expect(runs.completedRuns![0]!.inputPath).toBe("design.psd");
      expect(runs.completedRuns![0]!.durationSeconds).toBe(12.5);
      expect(runs.completedRuns![1]!.runId).toBe("run-failed-1");
      expect(runs.completedRuns![1]!.state).toBe("failed");
    });
  });

  describe("error path: non-2xx before stream", () => {
    it("invokes onError with ApiTransportError when run does not exist", async () => {
      const statuses: string[] = [];
      const errors: Error[] = [];

      await aggregate.execute({
        operation: "watch_progress",
        runId: { value: "nonexistent-run" },
        onStatus: (s) => statuses.push(s),
        onState: () => {},
        onProgress: () => {},
        onComplete: () => {},
        onError: (e) => errors.push(e),
      });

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
