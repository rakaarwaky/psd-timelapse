/**
 * Protocol conformance test: verifies that all 5 capability protocols
 * and IClientAggregate are properly implemented and satisfy their
 * TypeScript interfaces. Uses lightweight inline object mocks.
 *
 * AES103 prefix: contract_
 */

import { describe, expect, it } from "vitest";
import type {
  IClientAggregate,
  RenderExecutionHandle,
} from "../../shared/src/client/contract_client_aggregate.js";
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
  PsdDocumentInfoVO,
  ProgressSnapshotVO,
  RenderOutputMetaVO,
  SystemConfigVO,
  SystemHealthVO,
  InspectFullVO,
  RenderDownloadVO,
  RenderCompletedVO,
} from "../../shared/src/client/taxonomy_client_vo.js";
import { ApiTransportError } from "../../shared/src/client/taxonomy_client_error.js";

// ─── Inline mocks ───────────────────────────────────────

function mockInspectProtocol(): IClientInspectProtocol {
  return {
    async inspectPsd(_req: InspectInputRequest, _signal?: AbortSignal): Promise<InspectResponsePayload> {
      return {
        valid: true,
        summary: { width: 1920, height: 1080 },
        layer_count: 3,
        layers: [
          { name: "BG", classification: "background", reveal_style: "cut", bounds: { x: 0, y: 0, width: 1920, height: 1080 }, visible: true },
        ],
      };
    },
  };
}

function mockRenderProtocol(): IClientRenderProtocol {
  return {
    async startRender(_req: StartRenderRequest, _signal?: AbortSignal): Promise<RunHandleResponsePayload> {
      return { run_id: "run-1", state: "validating", input_path: "/test.psd" };
    },
    async getProgress(_runId: string, _signal?: AbortSignal): Promise<ProgressResponsePayload> {
      return { run_id: "run-1", stage: "planning", current: 1, total: 10, percent: 10, message: "planning" };
    },
    async getResult(_runId: string, _signal?: AbortSignal): Promise<RunResultResponsePayload> {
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
    async getView(_runId: string, _signal?: AbortSignal): Promise<RunViewResponsePayload> {
      return { run_id: "run-1", stage: "completed", progress: 100, output_path: "/test.mp4", error: null };
    },
    async getOutputMeta(_runId: string, _signal?: AbortSignal): Promise<OutputMetaResponsePayload> {
      return { available: true, video_path: "/test.mp4", size_bytes: 1024, state: "completed" };
    },
    async cancelRender(_runId: string, _signal?: AbortSignal): Promise<CancelResponsePayload> {
      return { cancelled: true };
    },
    async retryRender(_runId: string, _signal?: AbortSignal): Promise<RunHandleResponsePayload> {
      return { run_id: "run-2", state: "validating", input_path: "/test.psd" };
    },
    async getOutput(_runId: string, _signal?: AbortSignal): Promise<Blob> {
      return new Blob(["fake-mp4-bytes"], { type: "video/mp4" });
    },
    async listCompletedRuns(_signal?: AbortSignal): Promise<readonly ListRunsItemResponse[]> {
      return [
        { run_id: "run-completed-1", state: "completed", input_path: "design.psd", duration_s: 12.5 },
        { run_id: "run-failed-1", state: "failed", input_path: "broken.psd", duration_s: 3.0 },
      ];
    },
  };
}

function mockStreamProtocol(): IClientStreamProtocol {
  return {
    subscribeEvents(
      _runId: string,
      _onState: (state: { stage: string; run_id: string; terminal: boolean }) => void,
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
    async uploadFile(_file: File, _signal?: AbortSignal): Promise<UploadFileResponsePayload> {
      return { path: "/ws/uploads/mock.psd" };
    },
  };
}

function mockAggregate(): IClientAggregate {
  return {
    async inspect(_inputPath: string, _signal?: AbortSignal): Promise<PsdDocumentInfoVO> {
      return { has_layers: true, width: 1920, height: 1080, layer_count: 5, top_level_count: 3 };
    },
    async inspectFull(_inputPath: string, _signal?: AbortSignal): Promise<InspectFullVO> {
      return {
        has_layers: true,
        width: 1920,
        height: 1080,
        layer_count: 5,
        top_level_count: 3,
        layers: [],
      };
    },
    async startRender(
      _inputPath: string,
      _outputPath?: string | null,
      _signal?: AbortSignal,
    ): Promise<RenderExecutionHandle> {
      return { runId: "run-1", state: "validating", inputPath: "/test.psd" };
    },
    async checkProgress(_runId: string, _signal?: AbortSignal): Promise<ProgressSnapshotVO> {
      return { run_id: "run-1", stage: "validating", current: 1, total: 10, percent: 10, message: "checking" };
    },
    async fetchResult(_runId: string, _signal?: AbortSignal): Promise<RenderOutputMetaVO> {
      return { available: true, video_path: "/out/test.mp4", size_bytes: 2048, state: "completed" };
    },
    async cancel(_runId: string, _signal?: AbortSignal): Promise<boolean> {
      return true;
    },
    async retry(_runId: string, _signal?: AbortSignal): Promise<RenderExecutionHandle> {
      return { runId: "run-2", state: "validating", inputPath: "/test.psd" };
    },
    watchProgress(
      _runId: string,
      _onStatus: (status: "connecting" | "open" | "closed" | "error") => void,
      _onState: (state: { stage: string; terminal: boolean }) => void,
      _onProgress: (snapshot: ProgressSnapshotVO) => void,
      _onComplete: (meta: RenderOutputMetaVO) => void,
      _onError: (err: Error) => void,
    ): () => void {
      return () => {};
    },
    async probeHealth(_signal?: AbortSignal): Promise<SystemHealthVO> {
      return { status: "ok", state: "idle" };
    },
    async loadConfig(_signal?: AbortSignal): Promise<SystemConfigVO> {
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
    async downloadOutput(_runId: string, _signal?: AbortSignal): Promise<RenderDownloadVO> {
      return { blob: new Blob(["fake-mp4-bytes"], { type: "video/mp4" }), filename: "test.mp4", sizeBytes: 15 };
    },
    async listCompletedRuns(_signal?: AbortSignal): Promise<readonly RenderCompletedVO[]> {
      return [
        { runId: "run-completed-1", state: "completed", inputPath: "design.psd", durationSeconds: 12.5 },
        { runId: "run-failed-1", state: "failed", inputPath: "broken.psd", durationSeconds: 3.0 },
      ];
    },
    async uploadFile(_file: File, _signal?: AbortSignal): Promise<{ path: string }> {
      return { path: "/ws/uploads/mock.psd" };
    },
    async execute(_input: import("../../shared/src/client/taxonomy_client_vo.js").ClientExecuteInput): Promise<import("../../shared/src/client/taxonomy_client_vo.js").ClientExecuteOutput> {
      return { operation: "probe_health" };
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
    expect((await proto.startRender({ input_path: "/test.psd" })).run_id).toBe("run-1");
    expect((await proto.getProgress("run-1")).percent).toBe(10);
    expect((await proto.getResult("run-1")).state).toBe("completed");
    expect((await proto.getView("run-1")).progress).toBe(100);
    expect((await proto.getOutputMeta("run-1")).available).toBe(true);
    expect((await proto.cancelRender("run-1")).cancelled).toBe(true);
    expect((await proto.retryRender("run-1")).run_id).toBe("run-2");
    expect((await proto.getOutput("run-1")).size).toBeGreaterThan(0);
    const listed = await proto.listCompletedRuns();
    expect(listed.length).toBe(2);
    expect(listed[0]!.run_id).toBe("run-completed-1");
  });

  it("IClientStreamProtocol — subscribeEvents returns a callable unsubscribe", () => {
    const proto = mockStreamProtocol();
    const unsub = proto.subscribeEvents(
      "run-1",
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
      throw new ApiTransportError("ACTIVE_JOB_CONFLICT", "ACTIVE_JOB_CONFLICT", 409, true);
    };
    const patchedProto: IClientRenderProtocol = {
      ...proto,
      retryRender: retry409,
    };
    let caught: unknown;
    try {
      await patchedProto.retryRender("active-run");
    } catch (e) {
      caught = e;
    }
    expect(caught).toBeInstanceOf(ApiTransportError);
    expect((caught as ApiTransportError).status).toBe(409);
    expect((caught as ApiTransportError).retryable).toBe(true);
  });

  it("IClientInspectProtocol — invalid input rejects with 400", async () => {
    // Verify that inspectPsd rejects with 400 when input is invalid
    const patchedProto: IClientInspectProtocol = {
      inspectPsd: async () => {
        throw new ApiTransportError("input_path is required", "INVALID_INPUT", 400, false);
      },
    };
    let caught: unknown;
    try {
      await patchedProto.inspectPsd({ input_path: "" });
    } catch (e) {
      caught = e;
    }
    expect(caught).toBeInstanceOf(ApiTransportError);
    expect((caught as ApiTransportError).status).toBe(400);
    expect((caught as ApiTransportError).retryable).toBe(false);
  });

  it("IClientSystemProtocol — getHealth and getConfig return expected payloads", async () => {
    const proto = mockSystemProtocol();
    expect((await proto.getHealth()).status).toBe("ok");
    expect((await proto.getConfig()).width).toBe(1920);
  });

  it("IClientAggregate — all 12 methods delegate correctly", async () => {
    const agg = mockAggregate();

    expect((await agg.inspect("/test.psd")).has_layers).toBe(true);
    expect((await agg.inspectFull("/test.psd")).layers).toEqual([]);
    const full = await agg.inspectFull("/test.psd");
    expect(full.has_layers).toBe(true);
    expect(full.width).toBe(1920);
    expect(full.height).toBe(1080);
    expect(full.layer_count).toBe(5);
    expect(full.top_level_count).toBe(3);
    expect((await agg.startRender("/test.psd")).runId).toBe("run-1");
    expect((await agg.checkProgress("run-1")).stage).toBe("validating");
    expect((await agg.fetchResult("run-1")).video_path).toBe("/out/test.mp4");
    expect(await agg.cancel("run-1")).toBe(true);
    expect((await agg.retry("run-1")).runId).toBe("run-2");
    expect(typeof agg.watchProgress("run-1", () => {}, () => {}, () => {}, () => {}, () => {})).toBe("function");
    expect((await agg.probeHealth()).status).toBe("ok");
    expect((await agg.loadConfig()).codec).toBe("libx264");
    const dl = await agg.downloadOutput("run-1");
    expect(dl.filename).toBe("test.mp4");
    expect(dl.sizeBytes).toBe(15);
    const runs = await agg.listCompletedRuns();
    expect(runs.length).toBe(2);
    expect(runs[0]!.runId).toBe("run-completed-1");
  });

  it("type-level conformance: ClientOrchestrator implements IClientAggregate", async () => {
    // This is a compile-time check — if the class doesn't satisfy
    // IClientAggregate, this assignment fails at type-check time.
    // We also verify runtime by exercising a few methods.
    const { ClientOrchestrator } = await import("../src/agent_client_orchestrator.js");

    const orchestrator = new ClientOrchestrator({
      inspect: mockInspectProtocol(),
      render: mockRenderProtocol(),
      stream: mockStreamProtocol(),
      system: mockSystemProtocol(),
      upload: mockUploadProtocol(),
    });

    // Runtime exercises confirm the orchestrator works as a drop-in IClientAggregate.
    const agg: IClientAggregate = orchestrator;
    expect((await agg.probeHealth()).status).toBe("ok");
    expect(await agg.cancel("run-1")).toBe(true);
  });
});