/**
 * Protocol conformance test: verifies that mock implementations of
 * all client protocols and IClientAggregate can be defined and invoked.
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
  ClientExecuteInput,
  ClientExecuteOutput,
  ClientRoutePathVO,
  RunIdVO,
  StateEvent,
} from "../../shared/src/client/taxonomy_client_vo.js";

class MockTransport implements IClientTransportProtocol {
  async get<T>(_path: ClientRoutePathVO, _signal?: AbortSignal): Promise<T> {
    return {} as T;
  }
  async post<T, B = unknown>(
    _path: ClientRoutePathVO,
    _body?: B,
    _signal?: AbortSignal,
  ): Promise<T> {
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
  async getProgress(
    _runId: RunIdVO,
    _signal?: AbortSignal,
  ): Promise<ProgressResponsePayload> {
    return {
      run_id: "test-run",
      stage: "planning",
      current: 1,
      total: 10,
      percent: 10,
      message: "planning",
    };
  }
  async getResult(
    _runId: RunIdVO,
    _signal?: AbortSignal,
  ): Promise<RunResultResponsePayload> {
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
  async getView(
    _runId: RunIdVO,
    _signal?: AbortSignal,
  ): Promise<RunViewResponsePayload> {
    return {
      run_id: "test-run",
      stage: "completed",
      progress: 100,
      output_path: "/test.mp4",
      error: null,
    };
  }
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
  }
  async cancelRender(
    _runId: RunIdVO,
    _signal?: AbortSignal,
  ): Promise<CancelResponsePayload> {
    return { cancelled: true };
  }
  async retryRender(
    _runId: RunIdVO,
    _signal?: AbortSignal,
  ): Promise<RunHandleResponsePayload> {
    return {
      run_id: "test-run-2",
      state: "validating",
      input_path: "/test.psd",
    };
  }
  async getOutput(_runId: RunIdVO, _signal?: AbortSignal): Promise<Blob> {
    return new Blob(["fake-mp4-bytes"], { type: "video/mp4" });
  }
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
    ];
  }
}

class MockStreamProtocol implements IClientStreamProtocol {
  subscribeEvents(
    _runId: RunIdVO,
    _onState: (state: StateEvent) => void,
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
  async uploadFile(
    _file: File,
    _signal?: AbortSignal,
  ): Promise<UploadFileResponsePayload> {
    return { path: "/ws/uploads/mock.psd" };
  }
}

class MockClientAggregate implements IClientAggregate {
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
      case "start_render":
        return {
          operation: "start_render",
          handle: {
            runId: { value: "run-1" },
            state: "validating",
            inputPath: { value: "/test.psd" },
          },
        };
      case "watch_progress":
        return { operation: "watch_progress", unsubscribe: () => {} };

      case "upload_file":
        return {
          operation: "upload_file",
          uploadPath: { value: "/ws/uploads/mock.psd" },
        };
      default:
        return { operation: "probe_health" };
    }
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

    await expect(
      transport.get({ value: "/test" }, controller.signal),
    ).resolves.toEqual({});
    await expect(
      inspectProto.inspectPsd({ input_path: "/test.psd" }, controller.signal),
    ).resolves.toHaveProperty("valid", true);

    const runHandle = await renderProto.startRender(
      { input_path: "/test.psd" },
      controller.signal,
    );
    expect(runHandle.run_id).toBe("test-run");

    const unsub = streamProto.subscribeEvents(
      { value: "test-run" },
      () => {},
      () => {},
      () => {},
      () => {},
    );
    expect(typeof unsub).toBe("function");

    const health = await systemProto.getHealth(controller.signal);
    expect(health.status).toBe("ok");

    const upload = new MockUpload();
    const uploaded = await upload.uploadFile(
      new File(["psd"], "design.psd"),
      controller.signal,
    );
    expect(uploaded.path).toBe("/ws/uploads/mock.psd");
  });

  it("instantiates and exercises IClientAggregate facade", async () => {
    const aggregate: IClientAggregate = new MockClientAggregate();
    const controller = new AbortController();

    const doc = await aggregate.execute({
      operation: "inspect",
      inputPath: { value: "/test.psd" },
      signal: controller.signal,
    });
    expect(doc.info!.has_layers).toBe(true);

    const handle = await aggregate.execute({
      operation: "start_render",
      inputPath: { value: "/test.psd" },
      signal: controller.signal,
    });
    expect(handle.handle!.runId.value).toBe("run-1");

    const unsub = await aggregate.execute({
      operation: "watch_progress",
      runId: { value: "run-1" },
    });
    expect(typeof unsub.unsubscribe).toBe("function");

    const uploadResult = await aggregate.execute({
      operation: "upload_file",
      file: new File(["psd"], "design.psd"),
      signal: controller.signal,
    });
    expect(uploadResult.uploadPath!.value).toBe("/ws/uploads/mock.psd");
  });
});
