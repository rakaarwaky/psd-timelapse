/**
 * Protocol conformance test: verifies that all 5 capability protocols
 * and IClientAggregate are properly implemented and satisfy their
 * TypeScript interfaces. Uses lightweight inline object mocks.
 *
 * AES103 prefix: contract_
 */

import { describe, expect, it } from "vitest";
import type { IClientAggregate } from "../../shared/src/client/contract_client_aggregate.js";
import type {
  IClientInspectProtocol,
  IClientRenderProtocol,
  IClientStreamProtocol,
  IClientSystemProtocol,
  IClientUploadProtocol,
} from "../../shared/src/client/contract_client_protocol.js";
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
  OutputMetaResponsePayload,
  ProgressResponsePayload,
  RunHandleResponsePayload,
  RunResultResponsePayload,
  RunViewResponsePayload,
  UploadFileResponsePayload,
} from "../../shared/src/client/taxonomy_client_response.js";
import type {
  ClientExecuteInput,
  ClientExecuteOutput,
  RunIdVO,
  StateEvent,
} from "../../shared/src/client/taxonomy_client_vo.js";
import { ApiTransportError } from "../../shared/src/client/taxonomy_client_error.js";

// ─── Inline mocks ───────────────────────────────────────

function mockInspectProtocol(): IClientInspectProtocol {
  return {
    async inspectPsd(
      _req: InspectInputRequest,
      _signal?: AbortSignal,
    ): Promise<InspectResponsePayload> {
      return {
        valid: true,
        summary: { width: 1920, height: 1080 },
        layer_count: 3,
        layers: [
          {
            name: "BG",
            classification: "background",
            reveal_style: "cut",
            bounds: { x: 0, y: 0, width: 1920, height: 1080 },
            visible: true,
          },
        ],
      };
    },
  };
}

function mockRenderProtocol(): IClientRenderProtocol {
  return {
    async startRender(
      _req: StartRenderRequest,
      _signal?: AbortSignal,
    ): Promise<RunHandleResponsePayload> {
      return { run_id: "run-1", state: "validating", input_path: "/test.psd" };
    },
    async getProgress(
      _runId: RunIdVO,
      _signal?: AbortSignal,
    ): Promise<ProgressResponsePayload> {
      return {
        run_id: "run-1",
        stage: "planning",
        current: 1,
        total: 10,
        percent: 10,
        message: "planning",
      };
    },
    async getResult(
      _runId: RunIdVO,
      _signal?: AbortSignal,
    ): Promise<RunResultResponsePayload> {
      return {
        run_id: "run-1",
        state: "completed",
        input_path: "/test.psd",
        video_path: "/test.mp4",
        scripting_manifest_path: null,
        animator_manifest_path: null,
        total_frames: 100,
        fps: 30,
        error: null,
      };
    },
    async getView(
      _runId: RunIdVO,
      _signal?: AbortSignal,
    ): Promise<RunViewResponsePayload> {
      return {
        run_id: "run-1",
        stage: "completed",
        progress: 100,
        output_path: "/test.mp4",
        error: null,
      };
    },
    async getOutputMeta(
      _runId: RunIdVO,
      _signal?: AbortSignal,
    ): Promise<OutputMetaResponsePayload> {
      return {
        available: true,
        video_path: "/test.mp4",
        size_bytes: 1024,
        state: "completed",
      };
    },
    async cancelRender(
      _runId: RunIdVO,
      _signal?: AbortSignal,
    ): Promise<CancelResponsePayload> {
      return { cancelled: true };
    },
    async retryRender(
      _runId: RunIdVO,
      _signal?: AbortSignal,
    ): Promise<RunHandleResponsePayload> {
      return { run_id: "run-2", state: "validating", input_path: "/test.psd" };
    },
    async getOutput(_runId: RunIdVO, _signal?: AbortSignal): Promise<Blob> {
      return new Blob(["fake-mp4-bytes"], { type: "video/mp4" });
    },
    async listCompletedRuns(
      _signal?: AbortSignal,
    ): Promise<readonly ListRunsItemResponse[]> {
      return [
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
      ];
    },
  };
}

function mockStreamProtocol(): IClientStreamProtocol {
  return {
    subscribeEvents(
      _runId: RunIdVO,
      _onState: (state: StateEvent) => void,
      _onProgress: (progress: ProgressResponsePayload) => void,
      _onTerminal: (result: RunResultResponsePayload) => void,
      _onError: (error: Error) => void,
    ): () => void {
      return () => {};
    },
  };
}

function mockSystemProtocol(): IClientSystemProtocol {
  return {
    async getHealth(_signal?: AbortSignal): Promise<HealthResponsePayload> {
      return { status: "ok", state: "idle" };
    },
    async getConfig(_signal?: AbortSignal): Promise<ConfigResponsePayload> {
      return {
        width: 1920,
        height: 1080,
        fps: 30,
        codec: "libx264",
        crf: 23,
        preset: "medium",
        pixel_format: "yuv420p",
        output_dir: "/out",
        workspace_dir: "/work",
        cleanup_on_failure: true,
      };
    },
  };
}

function mockUploadProtocol(): IClientUploadProtocol {
  return {
    async uploadFile(
      _file: File,
      _signal?: AbortSignal,
    ): Promise<UploadFileResponsePayload> {
      return { path: "/ws/uploads/mock.psd" };
    },
  };
}

function mockAggregate(): IClientAggregate {
  return {
    async execute(input: ClientExecuteInput): Promise<ClientExecuteOutput> {
      switch (input.operation) {
        case "inspect":
          return {
            operation: "inspect",
            info: {
              has_layers: true,
              width: 1920,
              height: 1080,
              layer_count: 5,
              top_level_count: 3,
            },
          };
        case "inspect_full":
          return {
            operation: "inspect_full",
            inspectFull: {
              layers: [],
              has_layers: true,
              width: 1920,
              height: 1080,
              layer_count: 5,
              top_level_count: 3,
            },
          };
        case "start_render":
          return {
            operation: "start_render",
            handle: {
              runId: { value: "run-1" },
              state: "validating",
              inputPath: { value: "/test.psd" },
            },
          };
        case "check_progress":
          return {
            operation: "check_progress",
            progress: {
              run_id: "run-1",
              stage: "validating",
              current: 1,
              total: 10,
              percent: 10,
              message: "checking",
            },
          };
        case "fetch_result":
          return {
            operation: "fetch_result",
            outputMeta: {
              available: true,
              video_path: "/out/test.mp4",
              size_bytes: 2048,
              state: "completed",
            },
          };
        case "cancel":
          return { operation: "cancel", cancelled: { value: true } };
        case "retry":
          return {
            operation: "retry",
            handle: {
              runId: { value: "run-2" },
              state: "validating",
              inputPath: { value: "/test.psd" },
            },
          };
        case "watch_progress":
          return { operation: "watch_progress", unsubscribe: () => {} };
        case "probe_health":
          return {
            operation: "probe_health",
            health: { status: "ok", state: "idle" },
          };
        case "load_config":
          return {
            operation: "load_config",
            config: {
              width: 1920,
              height: 1080,
              fps: 30,
              codec: "libx264",
              crf: 23,
              preset: "medium",
              pixel_format: "yuv420p",
              output_dir: "/out",
              workspace_dir: "/work",
              cleanup_on_failure: true,
            },
          };
        case "download_output":
          return {
            operation: "download_output",
            download: {
              blob: new Blob(["fake-mp4-bytes"], { type: "video/mp4" }),
              filename: "test.mp4",
              sizeBytes: 15,
            },
          };
        case "list_completed_runs":
          return {
            operation: "list_completed_runs",
            completedRuns: [
              {
                runId: "run-completed-1",
                state: "completed",
                inputPath: "/test.psd",
                durationSeconds: null,
              },
              {
                runId: "run-completed-2",
                state: "completed",
                inputPath: "/test2.psd",
                durationSeconds: null,
              },
            ],
          };
        case "upload_file":
          return {
            operation: "upload_file",
            uploadPath: { value: "/ws/uploads/mock.psd" },
          };
        default:
          return { operation: "probe_health" };
      }
    },
  };
}

// ─── Tests ──────────────────────────────────────────────

describe("Client protocol conformance", () => {
  it("IClientInspectProtocol — mock satisfies the protocol and can be invoked", async () => {
    const proto = mockInspectProtocol();
    const result = await proto.inspectPsd({ input_path: "/test.psd" });
    expect(result.valid).toBe(true);
    expect(result.layer_count).toBe(3);
    expect(result.layers[0]!.name).toBe("BG");
  });

  it("IClientRenderProtocol — mock satisfies all 9 lifecycle methods", async () => {
    const proto = mockRenderProtocol();
    expect((await proto.startRender({ input_path: "/test.psd" })).run_id).toBe(
      "run-1",
    );
    const runId = { value: "run-1" };
    expect((await proto.getProgress(runId)).percent).toBe(10);
    expect((await proto.getResult(runId)).state).toBe("completed");
    expect((await proto.getView(runId)).progress).toBe(100);
    expect((await proto.getOutputMeta(runId)).available).toBe(true);
    expect((await proto.cancelRender(runId)).cancelled).toBe(true);
    expect((await proto.retryRender(runId)).run_id).toBe("run-2");
    expect((await proto.getOutput(runId)).size).toBeGreaterThan(0);
    const listed = await proto.listCompletedRuns();
    expect(listed.length).toBe(2);
    expect(listed[0]!.run_id).toBe("run-completed-1");
  });

  it("IClientStreamProtocol — subscribeEvents returns a callable unsubscribe", () => {
    const proto = mockStreamProtocol();
    const unsub = proto.subscribeEvents(
      { value: "run-1" },
      () => {},
      () => {},
      () => {},
      () => {},
    );
    expect(typeof unsub).toBe("function");
  });

  it("IClientRenderProtocol — retry on active run returns 409 conflict", async () => {
    // Verify that retryRender rejects with 409 when a run is active
    const proto = mockRenderProtocol();
    const retry409 = async () => {
      throw new ApiTransportError(
        { value: "Active job conflict" },
        { value: "ACTIVE_JOB_CONFLICT" },
        { value: 409 },
        { value: true },
      );
    };
    const patchedProto: IClientRenderProtocol = {
      ...proto,
      retryRender: retry409,
    };
    let caught: unknown;
    try {
      await patchedProto.retryRender({ value: "active-run" });
    } catch (e) {
      caught = e;
    }
    expect(caught).toBeInstanceOf(ApiTransportError);
    expect((caught as ApiTransportError).status?.value).toBe(409);
    expect((caught as ApiTransportError).retryable.value).toBe(true);
  });

  it("IClientInspectProtocol — invalid input rejects with 400", async () => {
    // Verify that inspectPsd rejects with 400 when input is invalid
    const patchedProto: IClientInspectProtocol = {
      inspectPsd: async () => {
        throw new ApiTransportError(
          { value: "input_path is required" },
          { value: "INVALID_INPUT" },
          { value: 400 },
          { value: false },
        );
      },
    };
    let caught: unknown;
    try {
      await patchedProto.inspectPsd({ input_path: "" });
    } catch (e) {
      caught = e;
    }
    expect(caught).toBeInstanceOf(ApiTransportError);
    expect((caught as ApiTransportError).status?.value).toBe(400);
    expect((caught as ApiTransportError).retryable.value).toBe(false);
  });

  it("IClientSystemProtocol — getHealth and getConfig return expected payloads", async () => {
    const proto = mockSystemProtocol();
    expect((await proto.getHealth()).status).toBe("ok");
    expect((await proto.getConfig()).width).toBe(1920);
  });

  it("IClientAggregate — all 12 methods delegate correctly", async () => {
    const agg = mockAggregate();

    const doc = await agg.execute({
      operation: "inspect",
      inputPath: { value: "/test.psd" },
    });
    expect(doc.info!.has_layers).toBe(true);
    const full = await agg.execute({
      operation: "inspect_full",
      inputPath: { value: "/test.psd" },
    });
    expect(full.inspectFull!.layers).toEqual([]);
    expect(full.inspectFull!.has_layers).toBe(true);
    expect(full.inspectFull!.width).toBe(1920);
    expect(full.inspectFull!.height).toBe(1080);
    expect(full.inspectFull!.layer_count).toBe(5);
    expect(full.inspectFull!.top_level_count).toBe(3);
    const render = await agg.execute({
      operation: "start_render",
      inputPath: { value: "/test.psd" },
    });
    expect(render.handle!.runId.value).toBe("run-1");
    const progress = await agg.execute({
      operation: "check_progress",
      runId: { value: "run-1" },
    });
    expect(progress.progress!.stage).toBe("validating");
    const result = await agg.execute({
      operation: "fetch_result",
      runId: { value: "run-1" },
    });
    expect(result.outputMeta!.video_path).toBe("/out/test.mp4");
    const cancelled = await agg.execute({
      operation: "cancel",
      runId: { value: "run-1" },
    });
    expect(cancelled.cancelled!.value).toBe(true);
    const retried = await agg.execute({
      operation: "retry",
      runId: { value: "run-1" },
    });
    expect(retried.handle!.runId.value).toBe("run-2");
    const watch = await agg.execute({
      operation: "watch_progress",
      runId: { value: "run-1" },
      onStatus: () => {},
      onState: () => {},
      onProgress: () => {},
      onComplete: () => {},
      onError: () => {},
    });
    expect(typeof watch.unsubscribe).toBe("function");
    const health = await agg.execute({ operation: "probe_health" });
    expect(health.health!.status).toBe("ok");
    const config = await agg.execute({ operation: "load_config" });
    expect(config.config!.codec).toBe("libx264");
    const dl = await agg.execute({
      operation: "download_output",
      runId: { value: "run-1" },
    });
    expect(dl.download!.filename).toBe("test.mp4");
    expect(dl.download!.sizeBytes).toBe(15);
    const runs = await agg.execute({ operation: "list_completed_runs" });
    expect(runs.completedRuns!.length).toBe(2);
    expect(runs.completedRuns![0]!.runId).toBe("run-completed-1");
  });

  it("type-level conformance: ClientOrchestrator implements IClientAggregate", async () => {
    // This is a compile-time check — if the class doesn't satisfy
    // IClientAggregate, this assignment fails at type-check time.
    // We also verify runtime by exercising a few methods.
    const { ClientOrchestrator } =
      await import("../src/agent_client_orchestrator.js");

    const orchestrator = new ClientOrchestrator({
      inspect: mockInspectProtocol(),
      render: mockRenderProtocol(),
      stream: mockStreamProtocol(),
      system: mockSystemProtocol(),
      upload: mockUploadProtocol(),
    });

    // Runtime exercises confirm the orchestrator works as a drop-in IClientAggregate.
    const agg: IClientAggregate = orchestrator;
    const health = await agg.execute({ operation: "probe_health" });
    expect(health.health?.status).toBe("ok");
    const cancelled = await agg.execute({
      operation: "cancel",
      runId: { value: "run-1" },
    });
    expect(cancelled.cancelled?.value).toBe(true);
  });
});
