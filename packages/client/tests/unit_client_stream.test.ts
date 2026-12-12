/**
 * Unit tests for ClientStream: SSE message parsing, event dispatch routing,
 * automatic terminal disconnect, 404-before-stream, stream-close-without-terminal.
 *
 * AES103 prefix: unit_
 */

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ClientStream } from "../src/capabilities_client_stream.js";
import {
  ApiTransportError,
  ServerStreamError,
} from "../../shared/src/client/taxonomy_client_error.js";

function sseText(frames: string): ReadableStream<Uint8Array> {
  const encoder = new TextEncoder();
  return new ReadableStream<Uint8Array>({
    start(controller) {
      controller.enqueue(encoder.encode(frames));
      controller.close();
    },
  });
}

function sseResponse(frames: string, status = 200): Response {
  return new Response(sseText(frames), {
    status,
    headers: { "Content-Type": "text/event-stream" },
  });
}

function errorJsonResponse(
  status: number,
  code: string,
  message: string,
): Response {
  return new Response(JSON.stringify({ error: { code, message } }), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function waitMicrotask(): Promise<void> {
  return new Promise((resolve) => {
    setTimeout(resolve, 10);
  });
}

describe("ClientStream", () => {
  let fetchMock: ReturnType<typeof vi.fn>;
  let stream: ClientStream;

  beforeEach(() => {
    fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    stream = new ClientStream({ baseUrl: "http://localhost:8000/api" });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  describe("SSE message parsing and event dispatch", () => {
    it("dispatches state events to onState callback", async () => {
      const sseData =
        'event: state\ndata: {"stage":"validating","run_id":"run-1","terminal":false}\n\n' +
        'event: terminal\ndata: {"run_id":"run-1","state":"completed","input_path":"/t.psd","video_path":"/o.mp4","scripting_manifest_path":null,"animator_manifest_path":null,"total_frames":100,"fps":30,"error":null}\n\n';
      fetchMock.mockResolvedValueOnce(sseResponse(sseData));

      const onState = vi.fn();
      const onProgress = vi.fn();
      const onTerminal = vi.fn();
      const onError = vi.fn();

      stream.subscribeEvents("run-1", onState, onProgress, onTerminal, onError);
      await waitMicrotask();

      expect(onState).toHaveBeenCalledWith({
        stage: { value: "validating" },
        runId: { value: "run-1" },
        terminal: { value: false },
      });
    });

    it("ignores state events that do not match the wire contract", async () => {
      const sseData =
        'event: state\ndata: {"stage":"validating","run_id":12,"terminal":false}\n\n' +
        'event: terminal\ndata: {"run_id":"run-1","state":"completed","input_path":"/t.psd","video_path":"/o.mp4","scripting_manifest_path":null,"animator_manifest_path":null,"total_frames":100,"fps":30,"error":null}\n\n';
      fetchMock.mockResolvedValueOnce(sseResponse(sseData));

      const onState = vi.fn();
      const onError = vi.fn();
      stream.subscribeEvents("run-1", onState, vi.fn(), vi.fn(), onError);
      await waitMicrotask();

      expect(onState).not.toHaveBeenCalled();
      expect(onError).not.toHaveBeenCalled();
    });

    it("dispatches progress events to onProgress callback", async () => {
      const sseData =
        'event: progress\ndata: {"run_id":"run-1","stage":"encoding","current":50,"total":100,"percent":50,"message":"Encoding"}\n\n' +
        'event: terminal\ndata: {"run_id":"run-1","state":"completed","input_path":"/t.psd","video_path":"/o.mp4","scripting_manifest_path":null,"animator_manifest_path":null,"total_frames":100,"fps":30,"error":null}\n\n';
      fetchMock.mockResolvedValueOnce(sseResponse(sseData));

      const onState = vi.fn();
      const onProgress = vi.fn();
      const onTerminal = vi.fn();
      const onError = vi.fn();

      stream.subscribeEvents("run-1", onState, onProgress, onTerminal, onError);
      await waitMicrotask();

      expect(onProgress).toHaveBeenCalledWith(
        expect.objectContaining({
          run_id: "run-1",
          stage: "encoding",
          percent: 50,
        }),
      );
    });

    it("dispatches terminal event and closes stream", async () => {
      const sseData =
        'event: terminal\ndata: {"run_id":"run-1","state":"completed","input_path":"/t.psd","video_path":"/o.mp4","scripting_manifest_path":null,"animator_manifest_path":null,"total_frames":100,"fps":30,"error":null}\n\n';
      fetchMock.mockResolvedValueOnce(sseResponse(sseData));

      const onState = vi.fn();
      const onProgress = vi.fn();
      const onTerminal = vi.fn();
      const onError = vi.fn();

      stream.subscribeEvents("run-1", onState, onProgress, onTerminal, onError);
      await waitMicrotask();

      expect(onTerminal).toHaveBeenCalledWith(
        expect.objectContaining({
          run_id: "run-1",
          state: "completed",
        }),
      );
      expect(onError).not.toHaveBeenCalled();
    });
  });

  describe("unsubscribe", () => {
    it("returns a function that aborts the stream", async () => {
      const neverEndingStream = new ReadableStream<Uint8Array>({
        start() {
          /* never closes */
        },
      });
      fetchMock.mockResolvedValueOnce(
        new Response(neverEndingStream, {
          status: 200,
          headers: { "Content-Type": "text/event-stream" },
        }),
      );

      const unsub = stream.subscribeEvents(
        "run-1",
        () => {},
        () => {},
        () => {},
        () => {},
      );

      expect(typeof unsub).toBe("function");
      unsub();
      await waitMicrotask();
    });
  });

  describe("error handling", () => {
    it("invokes onError with ApiTransportError on non-2xx response", async () => {
      fetchMock.mockResolvedValueOnce(
        errorJsonResponse(404, "RUN_NOT_FOUND", "Run not found"),
      );

      const onError = vi.fn();

      stream.subscribeEvents(
        "missing-run",
        () => {},
        () => {},
        () => {},
        onError,
      );
      await waitMicrotask();

      expect(onError).toHaveBeenCalledOnce();
      const err = onError.mock.calls[0]![0] as ApiTransportError;
      expect(err).toBeInstanceOf(ApiTransportError);
      expect(err.status?.value).toBe(404);
      expect(err.retryable.value).toBe(false);
    });

    it("invokes onError with ServerStreamError when stream closes without terminal", async () => {
      const sseData =
        'event: state\ndata: {"stage":"validating","run_id":"run-1","terminal":false}\n\n';
      fetchMock.mockResolvedValueOnce(sseResponse(sseData));

      const onError = vi.fn();

      stream.subscribeEvents(
        "run-1",
        () => {},
        () => {},
        () => {},
        onError,
      );
      await waitMicrotask();

      expect(onError).toHaveBeenCalledOnce();
      const err = onError.mock.calls[0]![0] as ServerStreamError;
      expect(err).toBeInstanceOf(ServerStreamError);
      expect(err.message).toBe("Stream closed without terminal event");
    });

    it("invokes onError with ServerStreamError on network failure during connect", async () => {
      fetchMock.mockRejectedValueOnce(new TypeError("Failed to fetch"));

      const onError = vi.fn();

      stream.subscribeEvents(
        "run-1",
        () => {},
        () => {},
        () => {},
        onError,
      );
      await waitMicrotask();

      expect(onError).toHaveBeenCalledOnce();
      const err = onError.mock.calls[0]![0] as ServerStreamError;
      expect(err).toBeInstanceOf(ServerStreamError);
      expect(err.message).toBe("Failed to fetch");
    });
  });

  describe("fetch configuration", () => {
    it("sends Accept: text/event-stream header", async () => {
      const sseData =
        'event: terminal\ndata: {"run_id":"run-1","state":"completed","input_path":"/t.psd","video_path":null,"scripting_manifest_path":null,"animator_manifest_path":null,"total_frames":0,"fps":30,"error":null}\n\n';
      fetchMock.mockResolvedValueOnce(sseResponse(sseData));

      stream.subscribeEvents(
        "run-1",
        () => {},
        () => {},
        () => {},
        () => {},
      );
      await waitMicrotask();

      const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
      expect((init.headers as Record<string, string>).Accept).toBe(
        "text/event-stream",
      );
    });

    it("builds correct URL with run_id", async () => {
      const sseData =
        'event: terminal\ndata: {"run_id":"abc-123","state":"completed","input_path":"/t.psd","video_path":null,"scripting_manifest_path":null,"animator_manifest_path":null,"total_frames":0,"fps":30,"error":null}\n\n';
      fetchMock.mockResolvedValueOnce(sseResponse(sseData));

      stream.subscribeEvents(
        "abc-123",
        () => {},
        () => {},
        () => {},
        () => {},
      );
      await waitMicrotask();

      const [url] = fetchMock.mock.calls[0] as [string];
      expect(url).toBe("http://localhost:8000/api/renders/abc-123/events");
    });
  });
});
