/**
 * Unit tests for ClientOrchestrator: all aggregate methods delegate
 * to injected capabilities and map wire payloads to domain VOs.
 *
 * AES103 prefix: unit_
 */

import { describe, expect, it, vi } from "vitest";
import { ClientOrchestrator } from "../src/agent_client_orchestrator.js";
import { ApiTransportError } from "../../shared/src/client/taxonomy_client_error.js";
import type {
  IClientInspectProtocol,
  IClientRenderProtocol,
  IClientStreamProtocol,
  IClientSystemProtocol,
  IClientUploadProtocol,
} from "../../shared/src/client/contract_client_protocol.js";
import type {
  RunIdVO,
  StateEvent,
} from "../../shared/src/client/taxonomy_client_vo.js";
import type {
  InspectResponsePayload,
  RunHandleResponsePayload,
  OutputMetaResponsePayload,
  RunViewResponsePayload,
  ProgressResponsePayload,
  RunResultResponsePayload,
  HealthResponsePayload,
  ConfigResponsePayload,
} from "../../shared/src/client/taxonomy_client_response.js";

function waitMicrotask(): Promise<void> {
  return new Promise((resolve) => {
    setTimeout(resolve, 10);
  });
}

function createMockInspect(): IClientInspectProtocol & {
  inspectPsd: ReturnType<typeof vi.fn>;
} {
  return { inspectPsd: vi.fn() };
}

function createMockRender(): IClientRenderProtocol & {
  startRender: ReturnType<typeof vi.fn>;
  getView: ReturnType<typeof vi.fn>;
  getOutputMeta: ReturnType<typeof vi.fn>;
  cancelRender: ReturnType<typeof vi.fn>;
  retryRender: ReturnType<typeof vi.fn>;
  getOutput: ReturnType<typeof vi.fn>;
  listCompletedRuns: ReturnType<typeof vi.fn>;
} {
  return {
    startRender: vi.fn(),
    getProgress: vi.fn(),
    getResult: vi.fn(),
    getView: vi.fn(),
    getOutputMeta: vi.fn(),
    cancelRender: vi.fn(),
    retryRender: vi.fn(),
    getOutput: vi.fn(),
    listCompletedRuns: vi.fn(),
  };
}

function createMockStream(): IClientStreamProtocol & {
  subscribeEvents: ReturnType<typeof vi.fn>;
} {
  return { subscribeEvents: vi.fn() };
}

function createMockSystem(): IClientSystemProtocol & {
  getHealth: ReturnType<typeof vi.fn>;
  getConfig: ReturnType<typeof vi.fn>;
} {
  return { getHealth: vi.fn(), getConfig: vi.fn() };
}

function createMockUpload(): IClientUploadProtocol & {
  uploadFile: ReturnType<typeof vi.fn>;
} {
  return { uploadFile: vi.fn() };
}

const FIXTURE_INSPECT_RESPONSE: InspectResponsePayload = {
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

const FIXTURE_RUN_HANDLE: RunHandleResponsePayload = {
  run_id: "run-1",
  state: "validating",
  input_path: "/test.psd",
};

const FIXTURE_VIEW: RunViewResponsePayload = {
  run_id: "run-1",
  stage: "encoding",
  progress: 50,
  output_path: null,
  error: null,
};

const FIXTURE_OUTPUT_META: OutputMetaResponsePayload = {
  available: true,
  video_path: "/out.mp4",
  size_bytes: 1024,
  state: "completed",
};

const FIXTURE_PROGRESS: ProgressResponsePayload = {
  run_id: "run-1",
  stage: "encoding",
  current: 50,
  total: 100,
  percent: 50,
  message: "Encoding",
};

const FIXTURE_RUN_RESULT: RunResultResponsePayload = {
  run_id: "run-1",
  state: "completed",
  input_path: "/test.psd",
  video_path: "/out.mp4",
  scripting_manifest_path: null,
  animator_manifest_path: null,
  total_frames: 100,
  fps: 30,
  error: null,
};

const FIXTURE_HEALTH: HealthResponsePayload = {
  status: "ok",
  state: "idle",
};

const FIXTURE_CONFIG: ConfigResponsePayload = {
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

function createOrchestrator(
  inspect = createMockInspect(),
  render = createMockRender(),
  stream = createMockStream(),
  system = createMockSystem(),
  upload = createMockUpload(),
) {
  return new ClientOrchestrator({ inspect, render, stream, system, upload });
}

describe("ClientOrchestrator", () => {
  describe("inspect", () => {
    it("delegates to inspectCapability.inspectPsd and maps to PsdDocumentInfoVO", async () => {
      const inspect = createMockInspect();
      inspect.inspectPsd.mockResolvedValueOnce(FIXTURE_INSPECT_RESPONSE);
      const orch = createOrchestrator(inspect);

      const result = await orch.inspect("/test.psd");

      expect(inspect.inspectPsd).toHaveBeenCalledWith(
        { input_path: "/test.psd" },
        undefined,
      );
      expect(result.has_layers).toBe(true);
      expect(result.width).toBe(1920);
      expect(result.height).toBe(1080);
      expect(result.layer_count).toBe(3);
      expect(result.top_level_count).toBe(3);
    });

    it("forwards AbortSignal", async () => {
      const inspect = createMockInspect();
      inspect.inspectPsd.mockResolvedValueOnce(FIXTURE_INSPECT_RESPONSE);
      const orch = createOrchestrator(inspect);
      const controller = new AbortController();

      await orch.inspect("/test.psd", controller.signal);

      const [, signal] = inspect.inspectPsd.mock.calls[0] as [
        unknown,
        AbortSignal,
      ];
      expect(signal).toBe(controller.signal);
    });

    it("maps has_layers=false when layer_count is 0", async () => {
      const inspect = createMockInspect();
      inspect.inspectPsd.mockResolvedValueOnce({
        valid: true,
        summary: { width: 800, height: 600 },
        layer_count: 0,
        layers: [],
      });
      const orch = createOrchestrator(inspect);

      const result = await orch.inspect("/empty.psd");

      expect(result.has_layers).toBe(false);
      expect(result.layer_count).toBe(0);
      expect(result.width).toBe(800);
    });
  });

  describe("startRender", () => {
    it("delegates to renderCapability.startRender and maps to RenderExecutionHandle", async () => {
      const render = createMockRender();
      render.startRender.mockResolvedValueOnce(FIXTURE_RUN_HANDLE);
      const orch = createOrchestrator(createMockInspect(), render);

      const result = await orch.startRender("/test.psd");

      expect(render.startRender).toHaveBeenCalledWith(
        { input_path: "/test.psd" },
        undefined,
      );
      expect(result.runId?.value).toBe("run-1");
      expect(result.state).toBe("validating");
      expect(result.inputPath?.value).toBe("/test.psd");
    });

    it("forwards AbortSignal", async () => {
      const render = createMockRender();
      render.startRender.mockResolvedValueOnce(FIXTURE_RUN_HANDLE);
      const orch = createOrchestrator(createMockInspect(), render);
      const controller = new AbortController();

      await orch.startRender("/test.psd", undefined, controller.signal);

      expect(render.startRender).toHaveBeenCalledWith(
        { input_path: "/test.psd" },
        controller.signal,
      );
    });

    it("includes output_path when provided", async () => {
      const render = createMockRender();
      render.startRender.mockResolvedValueOnce({
        run_id: "run-2",
        state: "validating",
        input_path: "/test.psd",
      });
      const orch = createOrchestrator(createMockInspect(), render);

      await orch.startRender("/test.psd", "/custom.mp4");

      const [body] = render.startRender.mock.calls[0] as [
        { input_path: string; output_path?: string },
      ];
      expect(body.output_path).toBe("/custom.mp4");
    });

    it("omits output_path when null", async () => {
      const render = createMockRender();
      render.startRender.mockResolvedValueOnce(FIXTURE_RUN_HANDLE);
      const orch = createOrchestrator(createMockInspect(), render);

      await orch.startRender("/test.psd", null);

      const [body] = render.startRender.mock.calls[0] as [
        { input_path: string; output_path?: string },
      ];
      expect(body.output_path).toBeUndefined();
    });
  });

  describe("checkProgress", () => {
    it("delegates to renderCapability.getView and maps to ProgressSnapshotVO", async () => {
      const render = createMockRender();
      render.getView.mockResolvedValueOnce(FIXTURE_VIEW);
      const orch = createOrchestrator(createMockInspect(), render);

      const result = await orch.checkProgress("run-1");

      expect(render.getView).toHaveBeenCalledWith(
        { value: "run-1" },
        undefined,
      );
      expect(result.run_id).toBe("run-1");
      expect(result.stage).toBe("encoding");
      expect(result.current).toBe(50);
      expect(result.percent).toBe(50);
      expect(result.message).toBe("");
    });
  });

  describe("fetchResult", () => {
    it("delegates to renderCapability.getOutputMeta and maps to RenderOutputMetaVO", async () => {
      const render = createMockRender();
      render.getOutputMeta.mockResolvedValueOnce(FIXTURE_OUTPUT_META);
      const orch = createOrchestrator(createMockInspect(), render);

      const result = await orch.fetchResult("run-1");

      expect(render.getOutputMeta).toHaveBeenCalledWith(
        { value: "run-1" },
        undefined,
      );
      expect(result.available).toBe(true);
      expect(result.video_path).toBe("/out.mp4");
      expect(result.size_bytes).toBe(1024);
      expect(result.state).toBe("completed");
    });
  });

  describe("cancel", () => {
    it("delegates to renderCapability.cancelRender and returns boolean", async () => {
      const render = createMockRender();
      render.cancelRender.mockResolvedValueOnce({ cancelled: true });
      const orch = createOrchestrator(createMockInspect(), render);

      const result = await orch.cancel("run-1");

      expect(render.cancelRender).toHaveBeenCalledWith(
        { value: "run-1" },
        undefined,
      );
      expect(result).toBe(true);
    });

    it("returns false when not cancelled", async () => {
      const render = createMockRender();
      render.cancelRender.mockResolvedValueOnce({ cancelled: false });
      const orch = createOrchestrator(createMockInspect(), render);

      const result = await orch.cancel("run-1");

      expect(result).toBe(false);
    });
  });

  describe("retry", () => {
    it("delegates to renderCapability.retryRender and maps to RenderExecutionHandle", async () => {
      const render = createMockRender();
      render.retryRender.mockResolvedValueOnce({
        run_id: "run-2",
        state: "validating",
        input_path: "/test.psd",
      });
      const orch = createOrchestrator(createMockInspect(), render);

      const result = await orch.retry("run-1");

      expect(render.retryRender).toHaveBeenCalledWith(
        { value: "run-1" },
        undefined,
      );
      expect(result.runId?.value).toBe("run-2");
      expect(result.state).toBe("validating");
      expect(result.inputPath?.value).toBe("/test.psd");
    });
  });

  describe("watchProgress — SSE lifecycle", () => {
    it("forwards AbortSignal to output metadata lookup after terminal", async () => {
      const stream = createMockStream();
      const render = createMockRender();
      render.getOutputMeta.mockResolvedValueOnce(FIXTURE_OUTPUT_META);
      stream.subscribeEvents.mockImplementationOnce(
        (
          _runId: RunIdVO,
          _onState: (state: StateEvent) => void,
          _onProgress: (progress: ProgressResponsePayload) => void,
          onTerminal: (result: RunResultResponsePayload) => void,
        ) => {
          onTerminal(FIXTURE_RUN_RESULT);
          return vi.fn();
        },
      );
      const orch = createOrchestrator(createMockInspect(), render, stream);
      const controller = new AbortController();

      await orch.execute({
        operation: "watch_progress",
        runId: { value: "run-1" },
        signal: controller.signal,
      });
      await waitMicrotask();

      expect(render.getOutputMeta).toHaveBeenCalledWith(
        { value: "run-1" },
        controller.signal,
      );
    });

    it("fires connecting→open→progress→terminal→closed in order", async () => {
      const stream = createMockStream();
      const render = createMockRender();
      render.getOutputMeta.mockResolvedValueOnce(FIXTURE_OUTPUT_META);

      let streamCb: {
        onState: (s: StateEvent) => void;
        onProgress: (p: ProgressResponsePayload) => void;
        onTerminal: (r: RunResultResponsePayload) => void;
        onError: (e: Error) => void;
      } | null = null;

      stream.subscribeEvents.mockImplementationOnce(
        (
          _runId: RunIdVO,
          onState: (s: StateEvent) => void,
          onProgress: (p: ProgressResponsePayload) => void,
          onTerminal: (r: RunResultResponsePayload) => void,
          onError: (e: Error) => void,
        ) => {
          streamCb = { onState, onProgress, onTerminal, onError };
          return () => {};
        },
      );

      const orch = createOrchestrator(createMockInspect(), render, stream);
      const statuses: string[] = [];
      const states: Array<{ stage: string; terminal: boolean }> = [];
      const progresses: Array<{
        run_id: string;
        stage: string;
        percent: number;
      }> = [];
      let completed: {
        available: boolean;
        video_path: string | null;
        size_bytes: number | null;
        state: string;
      } | null = null;

      orch.watchProgress(
        "run-1",
        (s) => statuses.push(s),
        (s) => states.push(s),
        (p) => progresses.push(p),
        (m) => {
          completed = m;
        },
        () => {},
      );

      // Simulate SSE events
      streamCb!.onState({
        stage: { value: "validating" },
        runId: { value: "run-1" },
        terminal: { value: false },
      });
      streamCb!.onProgress(FIXTURE_PROGRESS);
      streamCb!.onTerminal(FIXTURE_RUN_RESULT);

      await waitMicrotask();

      expect(statuses[0]).toBe("connecting");
      expect(statuses).toContain("open");
      expect(states[0]).toEqual({ stage: "validating", terminal: false });
      expect(progresses[0]).toEqual(
        expect.objectContaining({
          run_id: "run-1",
          stage: "encoding",
          percent: 50,
        }),
      );
      expect(completed).toEqual(
        expect.objectContaining({
          available: true,
          video_path: "/out.mp4",
          size_bytes: 1024,
        }),
      );
      expect(statuses).toContain("closed");
    });

    it("handles error-after-partial-progress (progress then error clears state)", async () => {
      const stream = createMockStream();
      let streamCb: {
        onState: (s: StateEvent) => void;
        onProgress: (p: ProgressResponsePayload) => void;
        onTerminal: (r: RunResultResponsePayload) => void;
        onError: (e: Error) => void;
      } | null = null;

      stream.subscribeEvents.mockImplementationOnce(
        (
          _runId: RunIdVO,
          onState: (s: StateEvent) => void,
          onProgress: (p: ProgressResponsePayload) => void,
          onTerminal: (r: RunResultResponsePayload) => void,
          onError: (e: Error) => void,
        ) => {
          streamCb = { onState, onProgress, onTerminal, onError };
          return () => {};
        },
      );

      const orch = createOrchestrator(
        createMockInspect(),
        createMockRender(),
        stream,
      );
      const statuses: string[] = [];
      const errors: Error[] = [];

      orch.watchProgress(
        "run-1",
        (s) => statuses.push(s),
        () => {},
        () => {},
        () => {},
        (e) => errors.push(e),
      );

      // Emit progress first, then error
      streamCb!.onProgress(FIXTURE_PROGRESS);
      streamCb!.onError(new Error("stream failed"));

      await waitMicrotask();

      expect(errors).toHaveLength(1);
      expect(errors[0]!.message).toBe("stream failed");
      expect(statuses).toContain("error");
      expect(statuses).toContain("connecting");
      expect(statuses).toContain("open");
    });

    it("handles terminal then getOutputMeta rejection — fires onError", async () => {
      const stream = createMockStream();
      const render = createMockRender();
      render.getOutputMeta.mockRejectedValueOnce(new Error("OUTPUT_NOT_FOUND"));

      let streamCb: {
        onState: (s: StateEvent) => void;
        onProgress: (p: ProgressResponsePayload) => void;
        onTerminal: (r: RunResultResponsePayload) => void;
        onError: (e: Error) => void;
      } | null = null;

      stream.subscribeEvents.mockImplementationOnce(
        (
          _runId: RunIdVO,
          onState: (s: StateEvent) => void,
          onProgress: (p: ProgressResponsePayload) => void,
          onTerminal: (r: RunResultResponsePayload) => void,
          onError: (e: Error) => void,
        ) => {
          streamCb = { onState, onProgress, onTerminal, onError };
          return () => {};
        },
      );

      const orch = createOrchestrator(createMockInspect(), render, stream);
      const statuses: string[] = [];
      const errors: Error[] = [];

      orch.watchProgress(
        "run-1",
        (s) => statuses.push(s),
        () => {},
        () => {},
        () => {},
        (e) => errors.push(e),
      );

      streamCb!.onTerminal(FIXTURE_RUN_RESULT);

      await waitMicrotask();

      expect(errors).toHaveLength(1);
      expect(errors[0]!.message).toBe("OUTPUT_NOT_FOUND");
      expect(statuses).toContain("closed");
    });

    it("handles already-terminal-at-stream-open (first frame terminal:true)", async () => {
      const stream = createMockStream();
      let streamCb: {
        onState: (s: StateEvent) => void;
        onProgress: (p: ProgressResponsePayload) => void;
        onTerminal: (r: RunResultResponsePayload) => void;
        onError: (e: Error) => void;
      } | null = null;

      stream.subscribeEvents.mockImplementationOnce(
        (
          _runId: RunIdVO,
          onState: (s: StateEvent) => void,
          onProgress: (p: ProgressResponsePayload) => void,
          onTerminal: (r: RunResultResponsePayload) => void,
          onError: (e: Error) => void,
        ) => {
          streamCb = { onState, onProgress, onTerminal, onError };
          return () => {};
        },
      );

      const render = createMockRender();
      render.getOutputMeta.mockResolvedValueOnce(FIXTURE_OUTPUT_META);

      const orch = createOrchestrator(createMockInspect(), render, stream);
      const statuses: string[] = [];
      const states: Array<{ stage: string; terminal: boolean }> = [];

      orch.watchProgress(
        "run-1",
        (s) => statuses.push(s),
        (s) => states.push(s),
        () => {},
        () => {},
        () => {},
      );

      // First event has terminal: true
      streamCb!.onState({
        stage: { value: "completed" },
        runId: { value: "run-1" },
        terminal: { value: true },
      });
      streamCb!.onTerminal(FIXTURE_RUN_RESULT);

      await waitMicrotask();

      // Open should still fire (queued via microtask), then closed.
      expect(statuses).toContain("connecting");
      expect(statuses).toContain("open");
      expect(statuses).toContain("closed");
      expect(states[0]).toEqual({ stage: "completed", terminal: true });
    });

    it("handles error-before-open (ApiTransportError before any onState/onProgress)", async () => {
      const stream = createMockStream();
      let onErrorCb: ((e: Error) => void) | null = null;

      stream.subscribeEvents.mockImplementationOnce(
        (
          _runId: RunIdVO,
          _onState: (s: StateEvent) => void,
          _onProgress: (p: ProgressResponsePayload) => void,
          _onTerminal: (r: RunResultResponsePayload) => void,
          onError: (e: Error) => void,
        ) => {
          onErrorCb = onError;
          return () => {};
        },
      );

      const orch = createOrchestrator(
        createMockInspect(),
        createMockRender(),
        stream,
      );
      const statuses: string[] = [];
      const errors: Error[] = [];

      orch.watchProgress(
        "missing-run",
        (s) => statuses.push(s),
        () => {},
        () => {},
        () => {},
        (e) => errors.push(e),
      );

      // Error before any state/progress
      onErrorCb!(new Error("RUN_NOT_FOUND"));

      await waitMicrotask();

      expect(errors).toHaveLength(1);
      expect(statuses).toContain("connecting");
      expect(statuses).toContain("error");
      // Open is queued after subscribeEvents returns successfully,
      // so it still fires even after the error callback.
      expect(statuses).toContain("open");
    });

    it("returns unsubscribe function from subscribeEvents", () => {
      const stream = createMockStream();
      const unsub = vi.fn();
      stream.subscribeEvents.mockReturnValueOnce(unsub);

      const orch = createOrchestrator(
        createMockInspect(),
        createMockRender(),
        stream,
      );
      const result = orch.watchProgress(
        "run-1",
        () => {},
        () => {},
        () => {},
        () => {},
        () => {},
      );

      expect(typeof result).toBe("function");
    });
  });

  describe("probeHealth", () => {
    it("delegates to systemCapability.getHealth and maps to SystemHealthVO", async () => {
      const system = createMockSystem();
      system.getHealth.mockResolvedValueOnce(FIXTURE_HEALTH);
      const orch = createOrchestrator(
        createMockInspect(),
        createMockRender(),
        createMockStream(),
        system,
      );

      const result = await orch.probeHealth();

      expect(system.getHealth).toHaveBeenCalledWith(undefined);
      expect(result.status).toBe("ok");
      expect(result.state).toBe("idle");
    });

    it("forwards AbortSignal", async () => {
      const system = createMockSystem();
      system.getHealth.mockResolvedValueOnce(FIXTURE_HEALTH);
      const orch = createOrchestrator(
        createMockInspect(),
        createMockRender(),
        createMockStream(),
        system,
      );
      const controller = new AbortController();

      await orch.probeHealth(controller.signal);

      const [signal] = system.getHealth.mock.calls[0] as [AbortSignal];
      expect(signal).toBe(controller.signal);
    });
  });

  describe("loadConfig", () => {
    it("delegates to systemCapability.getConfig and maps to SystemConfigVO", async () => {
      const system = createMockSystem();
      system.getConfig.mockResolvedValueOnce(FIXTURE_CONFIG);
      const orch = createOrchestrator(
        createMockInspect(),
        createMockRender(),
        createMockStream(),
        system,
      );

      const result = await orch.loadConfig();

      expect(system.getConfig).toHaveBeenCalledWith(undefined);
      expect(result.width).toBe(1920);
      expect(result.height).toBe(1080);
      expect(result.fps).toBe(30);
      expect(result.codec).toBe("libx264");
      expect(result.crf).toBe(23);
      expect(result.preset).toBe("medium");
      expect(result.pixel_format).toBe("yuv420p");
      expect(result.output_dir).toBe("/output");
      expect(result.workspace_dir).toBe("/workspace");
      expect(result.cleanup_on_failure).toBe(true);
    });

    it("forwards AbortSignal", async () => {
      const system = createMockSystem();
      system.getConfig.mockResolvedValueOnce(FIXTURE_CONFIG);
      const orch = createOrchestrator(
        createMockInspect(),
        createMockRender(),
        createMockStream(),
        system,
      );
      const controller = new AbortController();

      await orch.loadConfig(controller.signal);

      const [signal] = system.getConfig.mock.calls[0] as [AbortSignal];
      expect(signal).toBe(controller.signal);
    });
  });

  describe("inspectFull", () => {
    it("delegates to inspectCapability.inspectPsd and returns PsdDocumentInfoVO fields + layers", async () => {
      const inspect = createMockInspect();
      inspect.inspectPsd.mockResolvedValueOnce(FIXTURE_INSPECT_RESPONSE);
      const orch = createOrchestrator(inspect);

      const result = await orch.inspectFull("/test.psd");

      expect(inspect.inspectPsd).toHaveBeenCalledWith(
        { input_path: "/test.psd" },
        undefined,
      );
      expect(result.has_layers).toBe(true);
      expect(result.width).toBe(1920);
      expect(result.height).toBe(1080);
      expect(result.layer_count).toBe(3);
      expect(result.top_level_count).toBe(3);
      expect(result.layers).toHaveLength(3);
      expect(result.layers[0]).toEqual({
        name: "Background",
        classification: "background",
        reveal_style: "cut",
        bounds: { x: 0, y: 0, width: 1920, height: 1080 },
        visible: true,
      });
    });

    it("forwards AbortSignal", async () => {
      const inspect = createMockInspect();
      inspect.inspectPsd.mockResolvedValueOnce(FIXTURE_INSPECT_RESPONSE);
      const orch = createOrchestrator(inspect);
      const controller = new AbortController();

      await orch.inspectFull("/test.psd", controller.signal);

      const [, signal] = inspect.inspectPsd.mock.calls[0] as [
        unknown,
        AbortSignal,
      ];
      expect(signal).toBe(controller.signal);
    });
  });

  describe("downloadOutput", () => {
    it("returns {blob, filename, sizeBytes} with default filename", async () => {
      const render = createMockRender();
      const blob = new Blob(["fake-mp4-bytes"], { type: "video/mp4" });
      render.getOutput.mockResolvedValueOnce(blob);
      const orch = createOrchestrator(createMockInspect(), render);

      const result = await orch.downloadOutput("run-1");

      expect(render.getOutput).toHaveBeenCalledWith(
        { value: "run-1" },
        undefined,
      );
      expect(result.blob).toBe(blob);
      expect(result.filename).toBe("timelapse_run-1.mp4");
      expect(result.sizeBytes).toBe(blob.size);
    });

    it("forwards AbortSignal", async () => {
      const render = createMockRender();
      render.getOutput.mockResolvedValueOnce(
        new Blob(["x"], { type: "video/mp4" }),
      );
      const orch = createOrchestrator(createMockInspect(), render);
      const controller = new AbortController();

      await orch.downloadOutput("run-1", controller.signal);

      const [, signal] = render.getOutput.mock.calls[0] as [
        string,
        AbortSignal,
      ];
      expect(signal).toBe(controller.signal);
    });

    it("propagates ApiTransportError from getOutput without wrapping", async () => {
      const render = createMockRender();
      render.getOutput.mockRejectedValueOnce(
        new ApiTransportError(
          { value: "not found" },
          { value: "RUN_NOT_FOUND" },
          { value: 404 },
          { value: false },
        ),
      );
      const orch = createOrchestrator(createMockInspect(), render);

      await expect(orch.downloadOutput("missing")).rejects.toBeInstanceOf(
        ApiTransportError,
      );
    });
  });

  describe("listCompletedRuns", () => {
    it("maps run_id->runId, input_path->inputPath, duration_s->durationSeconds", async () => {
      const render = createMockRender();
      render.listCompletedRuns.mockResolvedValueOnce([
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
      ]);
      const orch = createOrchestrator(createMockInspect(), render);

      const result = await orch.listCompletedRuns();

      expect(render.listCompletedRuns).toHaveBeenCalledWith(undefined);
      expect(result).toHaveLength(2);
      expect(result[0]).toEqual({
        runId: "run-completed-1",
        state: "completed",
        inputPath: "design.psd",
        durationSeconds: 12.5,
      });
      expect(result[1]).toEqual({
        runId: "run-failed-1",
        state: "failed",
        inputPath: "broken.psd",
        durationSeconds: 3.0,
      });
    });

    it("maps duration_s: null to durationSeconds: null (not 0)", async () => {
      const render = createMockRender();
      render.listCompletedRuns.mockResolvedValueOnce([
        {
          run_id: "run-no-duration",
          state: "completed",
          input_path: "design.psd",
          duration_s: null,
        },
      ]);
      const orch = createOrchestrator(createMockInspect(), render);

      const result = await orch.listCompletedRuns();

      expect(result[0]!.durationSeconds).toBeNull();
    });

    it("forwards AbortSignal", async () => {
      const render = createMockRender();
      render.listCompletedRuns.mockResolvedValueOnce([]);
      const orch = createOrchestrator(createMockInspect(), render);
      const controller = new AbortController();

      await orch.listCompletedRuns(controller.signal);

      const [signal] = render.listCompletedRuns.mock.calls[0] as [AbortSignal];
      expect(signal).toBe(controller.signal);
    });
  });
});
