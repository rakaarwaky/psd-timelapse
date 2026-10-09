/**
 * Mock fetch router for API-layer contract tests and component tests.
 * No network in unit tests: every route must be registered here, and an
 * unregistered call throws so silent surprises are impossible.
 */

export interface RecordedCall {
  key: string;
  method: string;
  path: string;
  body: unknown;
  headers: Record<string, string>;
}

export interface Descriptor {
  status?: number;
  body?: unknown;
  /** When set, the response resolves only after this promise settles (in-flight simulation). */
  wait?: Promise<unknown>;
  /** Simulates transport failure (fetch rejects). */
  network?: boolean;
  /** Simulates a body that is not valid JSON. */
  badJson?: boolean;
}

export type Responder =
  Descriptor | ((call: RecordedCall) => Descriptor | Promise<Descriptor>);

export function ok(body: unknown): Descriptor {
  return { status: 200, body };
}

export function envelope(
  status: number,
  code: string,
  message: string,
  stage: string,
): Descriptor {
  return { status, body: { error: { code, message, stage } } };
}

export function down(): Descriptor {
  return { network: true };
}

function makeResponse(status: number, body: unknown, badJson = false) {
  const boom = async (): Promise<never> => {
    throw new SyntaxError("Unexpected end of JSON input");
  };
  // A real Response carries text; .json() only succeeds if that text is valid JSON.
  // Mirroring it here keeps a plain-text error body (e.g. "upstream exploded") from
  // resolving through .json() and hiding the client's text-fallback path.
  const textBody = typeof body === "string" ? body : JSON.stringify(body);
  const value = {
    ok: status >= 200 && status < 300,
    status,
    statusText: "",
    json: badJson ? boom : async () => JSON.parse(textBody) as unknown,
    text: badJson ? boom : async () => textBody,
    clone() {
      return value;
    },
  };
  // The client only uses ok/status/statusText/json/text/clone.
  return value as unknown as Response;
}

export class MockApi {
  readonly calls: RecordedCall[] = [];
  /** Mutable so function responders can mirror a changing controller state. */
  controllerState = "idle";
  private queues = new Map<string, Responder[]>();

  on(key: string, ...responders: Responder[]): void {
    this.queues.set(key, [...responders]);
  }

  callsFor(key: string): RecordedCall[] {
    return this.calls.filter((c) => c.key === key);
  }

  has(key: string): boolean {
    return this.queues.has(key);
  }

  count(key: string): number {
    return this.callsFor(key).length;
  }

  readonly fetch = async (
    input: unknown,
    init?: RequestInit,
  ): Promise<Response> => {
    const url = new URL(String(input));
    const method = (init?.method ?? "GET").toUpperCase();
    const key = `${method} ${url.pathname}`;
    const headers = (init?.headers ?? {}) as Record<string, string>;
    const body = typeof init?.body === "string" ? JSON.parse(init.body) : null;
    const call: RecordedCall = {
      key,
      method,
      path: url.pathname,
      body,
      headers,
    };
    this.calls.push(call);
    const queue = this.queues.get(key);
    if (queue === undefined || queue.length === 0) {
      throw new Error(`Unexpected API call: ${key}`);
    }
    const responder =
      queue.length > 1 ? (queue.shift() as Responder) : queue[0];
    const d = await (typeof responder === "function"
      ? responder(call)
      : responder);
    if (d.network) throw new TypeError("fetch failed");
    if (d.wait) await d.wait;
    return makeResponse(d.status ?? 200, d.body, d.badJson);
  };
}

/** Standard fixtures mirroring the real Python API payloads. */
export const FIXTURES = {
  health: (state: string) => ({ status: "ok", state }),
  config: {
    width: 1080,
    height: 1920,
    fps: 30,
    codec: "h264",
    crf: 18,
    preset: "veryfast",
    pixel_format: "yuv420p",
    output_dir: "/data/out",
    workspace_dir: "/data/ws",
    cleanup_on_failure: true,
  },
  inspectOk: {
    valid: true,
    input_path: "/data/input/art.psd",
    layer_count: 3,
    layers: [
      { name: "background", type: "pixel", visible: true },
      { name: "ink", type: "pixel", visible: true },
      { name: "notes", type: "text", visible: false },
    ],
  },
  handle: (runId: string, state = "validating") => ({
    run_id: runId,
    state,
    input_path: "/data/input/art.psd",
  }),
  progress: (runId: string, over: Partial<Record<string, unknown>> = {}) => ({
    run_id: runId,
    stage: "animating",
    current: 4,
    total: 10,
    percent: 40,
    message: "animating layers",
    ...over,
  }),
  resultCompleted: (runId: string) => ({
    run_id: runId,
    state: "completed",
    input_path: "/data/input/art.psd",
    video_path: "/data/out/art.mp4",
    scripting_manifest_path: null,
    animator_manifest_path: null,
    total_frames: 300,
    fps: 30,
    error: null,
  }),
  resultFailed: (runId: string) => ({
    run_id: runId,
    state: "failed",
    input_path: "/data/input/art.psd",
    video_path: null,
    scripting_manifest_path: null,
    animator_manifest_path: null,
    total_frames: 0,
    fps: 30,
    error: {
      code: "RENDER_FAILED",
      message: "Encoder crashed.",
      stage: "encoding",
    },
  }),
  resultCancelled: (runId: string) => ({
    run_id: runId,
    state: "cancelled",
    input_path: "/data/input/art.psd",
    video_path: null,
    scripting_manifest_path: null,
    animator_manifest_path: null,
    total_frames: 0,
    fps: 30,
    error: null,
  }),
  metaAvailable: {
    available: true,
    path: "/data/out/art.mp4",
    size_bytes: 5242880,
  },
  metaMissing: { available: false },
  conflict: envelope(
    409,
    "ACTIVE_JOB_CONFLICT",
    "A render is already active.",
    "start",
  ),
};
