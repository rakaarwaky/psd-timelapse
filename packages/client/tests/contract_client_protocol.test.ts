/**
 * Protocol conformance test: verifies that mock implementations of
 * all client protocols and IClientAggregate can be defined and invoked.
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
  IClientTransportProtocol,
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
  InspectFullVO,
  PsdDocumentInfoVO,
  ProgressSnapshotVO,
  RenderCompletedVO,
  RenderDownloadVO,
  RenderOutputMetaVO,
  SystemConfigVO,
  SystemHealthVO,
} from "../../shared/src/client/taxonomy_client_vo.js";

class MockTransport implements IClientTransportProtocol {
  async get<T>(_path: string, _signal?: AbortSignal): Promise<T> {
    return {} as T;
  }
  async post<T, B = unknown>(_path: string, _body?: B, _signal?: AbortSignal): Promise<T> {
    return {} as T;
  }
}

class MockInspectProtocol implements IClientInspectProtocol {
  async inspectPsd(
    _request: InspectInputRequest,
    _signal?: AbortSignal,
  ): Promise<InspectResponsePayload> {
    return {
      valid: true,
      summary: {},
      layer_count: 0,
      layers: [],
    };
  }
}

class MockRenderProtocol implements IClientRenderProtocol {
  async startRender(
    _request: StartRenderRequest,
    _signal?: AbortSignal,
  ): Promise<RunHandleResponsePayload> {
    return { run_id: "test-run", state: "validating", input_path: "/test.psd" };
  }
  async getProgress(_runId: string, _signal?: AbortSignal): Promise<ProgressResponsePayload> {
    return {
      run_id: "test-run",
      stage: "planning",
      current: 1,
      total: 10,
      percent: 10,
      message: "planning",
    };
  }
  async getResult(_runId: string, _signal?: AbortSignal): Promise<RunResultResponsePayload> {
    return {
      run_id: "test-run",
      state: "completed",
      input_path: "/test.psd",
      video_path: "/test.mp4",
      scripting_manifest_path: null,
      animator_manifest_path: null,
      total_frames: 100,
      fps: 30,
      error: null,
    };
  }
  async getView(_runId: string, _signal?: AbortSignal): Promise<RunViewResponsePayload> {
    return {
      run_id: "test-run",
      stage: "completed",
      progress: 100,
      output_path: "/test.mp4",
      error: null,
    };
  }
  async getOutputMeta(_runId: string, _signal?: AbortSignal): Promise<OutputMetaResponsePayload> {
    return {
      available: true,
      video_path: "/test.mp4",
      size_bytes: 1024,
      state: "completed",
    };
  }
  async cancelRender(_runId: string, _signal?: AbortSignal): Promise<CancelResponsePayload> {
    return { cancelled: true };
  }
  async retryRender(
    _runId: string,
    _signal?: AbortSignal,
  ): Promise<RunHandleResponsePayload> {
    return { run_id: "test-run-2", state: "validating", input_path: "/test.psd" };
  }
  async getOutput(_runId: string, _signal?: AbortSignal): Promise<Blob> {
    return new Blob(["fake-mp4-bytes"], { type: "video/mp4" });
  }
  async listCompletedRuns(_signal?: AbortSignal): Promise<readonly ListRunsItemResponse[]> {
    return [
      { run_id: "run-completed-1", state: "completed", input_path: "design.psd", duration_s: 12.5 },
    ];
  }
}

class MockStreamProtocol implements IClientStreamProtocol {
  subscribeEvents(
    _runId: string,
    _onState: (state: { stage: string; run_id: string; terminal: boolean }) => void,
    _onProgress: (progress: ProgressResponsePayload) => void,
    _onTerminal: (result: RunResultResponsePayload) => void,
    _onError: (error: Error) => void,
  ): () => void {
    return () => {};
  }
}

class MockSystemProtocol implements IClientSystemProtocol {
  async getHealth(_signal?: AbortSignal): Promise<HealthResponsePayload> {
    return { status: "ok", state: "idle" };
  }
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
  }
}

class MockUpload implements IClientUploadProtocol {
  async uploadFile(_file: File, _signal?: AbortSignal): Promise<UploadFileResponsePayload> {
    return { path: "/ws/uploads/mock.psd" };
  }
}

class MockClientAggregate implements IClientAggregate {
  async inspect(_inputPath: string, _signal?: AbortSignal): Promise<PsdDocumentInfoVO> {
    return {
      has_layers: true,
      width: 1920,
      height: 1080,
      layer_count: 5,
      top_level_count: 3,
    };
  }
  async inspectFull(_inputPath: string, _signal?: AbortSignal): Promise<InspectFullVO> {
    return {
      has_layers: true,
      width: 1920,
      height: 1080,
      layer_count: 5,
      top_level_count: 3,
      layers: [],
    };
  }
  async startRender(
    _inputPath: string,
    _outputPath?: string | null,
    _signal?: AbortSignal,
  ): Promise<RenderExecutionHandle> {
    return { runId: "run-1", state: "validating", inputPath: "/test.psd" };
  }
  async checkProgress(_runId: string, _signal?: AbortSignal): Promise<ProgressSnapshotVO> {
    return {
      run_id: "run-1",
      stage: "validating",
      current: 1,
      total: 10,
      percent: 10,
      message: "checking",
    };
  }
  async fetchResult(_runId: string, _signal?: AbortSignal): Promise<RenderOutputMetaVO> {
    return {
      available: true,
      video_path: "/out/test.mp4",
      size_bytes: 2048,
      state: "completed",
    };
  }
  async cancel(_runId: string, _signal?: AbortSignal): Promise<boolean> {
    return true;
  }
  async retry(_runId: string, _signal?: AbortSignal): Promise<RenderExecutionHandle> {
    return { runId: "run-2", state: "validating", inputPath: "/test.psd" };
  }
  watchProgress(
    _runId: string,
    _onStatus: (status: "connecting" | "open" | "closed" | "error") => void,
    _onState: (state: { stage: string; terminal: boolean }) => void,
    _onProgress: (snapshot: ProgressSnapshotVO) => void,
    _onComplete: (meta: RenderOutputMetaVO) => void,
    _onError: (err: Error) => void,
  ): () => void {
    return () => {};
  }
  async probeHealth(_signal?: AbortSignal): Promise<SystemHealthVO> {
    return { status: "ok", state: "idle" };
  }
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
  }
  async downloadOutput(_runId: string, _signal?: AbortSignal): Promise<RenderDownloadVO> {
    return { blob: new Blob(["fake-mp4-bytes"], { type: "video/mp4" }), filename: "test.mp4", sizeBytes: 15 };
  }
  async listCompletedRuns(_signal?: AbortSignal): Promise<readonly RenderCompletedVO[]> {
    return [
      { runId: "run-completed-1", state: "completed", inputPath: "design.psd", durationSeconds: 12.5 },
    ];
  }
  async uploadFile(_file: File, _signal?: AbortSignal): Promise<{ path: string }> {
    return { path: "/ws/uploads/mock.psd" };
  }
}

describe("Protocol and Aggregate conformance", () => {
  it("instantiates and exercises subsystem protocol implementations", async () => {
    const transport = new MockTransport();
    const inspectProto = new MockInspectProtocol();
    const renderProto = new MockRenderProtocol();
    const streamProto = new MockStreamProtocol();
    const systemProto = new MockSystemProtocol();

    const controller = new AbortController();

    await expect(transport.get("/test", controller.signal)).resolves.toEqual({});
    await expect(
      inspectProto.inspectPsd({ input_path: "/test.psd" }, controller.signal),
    ).resolves.toHaveProperty("valid", true);

    const runHandle = await renderProto.startRender(
      { input_path: "/test.psd" },
      controller.signal,
    );
    expect(runHandle.run_id).toBe("test-run");

    const unsub = streamProto.subscribeEvents(
      "test-run",
      () => {},
      () => {},
      () => {},
      () => {},
    );
    expect(typeof unsub).toBe("function");

    const health = await systemProto.getHealth(controller.signal);
    expect(health.status).toBe("ok");

    const upload = new MockUpload();
    const uploaded = await upload.uploadFile(new File(["psd"], "design.psd"), controller.signal);
    expect(uploaded.path).toBe("/ws/uploads/mock.psd");
  });

  it("instantiates and exercises IClientAggregate facade", async () => {
    const aggregate: IClientAggregate = new MockClientAggregate();
    const controller = new AbortController();

    const doc = await aggregate.inspect("/test.psd", controller.signal);
    expect(doc.has_layers).toBe(true);

    const handle = await aggregate.startRender("/test.psd", null, controller.signal);
    expect(handle.runId).toBe("run-1");

    const unsub = aggregate.watchProgress(
      "run-1",
      () => {},
      () => {},
      () => {},
      () => {},
      () => {},
    );
    expect(typeof unsub).toBe("function");

    const uploadResult = await aggregate.uploadFile(new File(["psd"], "design.psd"), controller.signal);
    expect(uploadResult.path).toBe("/ws/uploads/mock.psd");
  });
});
