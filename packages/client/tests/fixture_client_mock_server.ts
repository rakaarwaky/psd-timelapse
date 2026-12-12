// @vitest-environment node
/**
 * Mock HTTP server for integration tests of the client transport layer.
 *
 * Serves canned FastAPI-compatible responses on an ephemeral port.
 * Zero new dependencies — uses Node's built-in `node:http` only.
 */

import {
  createServer,
  type IncomingMessage,
  type Server,
  type ServerResponse,
} from "node:http";
import type { AddressInfo } from "node:net";

// ── Response types ──────────────────────────────────────

interface RunState {
  runId: string;
  state: string;
  inputPath: string;
  outputPath: string | null;
  videoPath: string | null;
  sizeBytes: number | null;
  stage: string;
  progress: number;
  cancelled: boolean;
}

// ── SSE frame builders ──────────────────────────────────

function stateFrame(stage: string, runId: string, terminal: boolean): string {
  return `id: 1\nevent: state\ndata: ${JSON.stringify({ stage, run_id: runId, terminal })}\n\n`;
}

function progressFrame(
  runId: string,
  stage: string,
  current: number,
  total: number,
  percent: number,
  message: string,
): string {
  return `id: 2\nevent: progress\ndata: ${JSON.stringify({ run_id: runId, stage, current, total, percent, message })}\n\n`;
}

function terminalFrame(
  runId: string,
  state: string,
  inputPath: string,
  videoPath: string | null,
): string {
  return `id: 3\nevent: terminal\ndata: ${JSON.stringify({ run_id: runId, state, input_path: inputPath, video_path: videoPath, scripting_manifest_path: null, animator_manifest_path: null, total_frames: 100, fps: 30, error: null })}\n\n`;
}

// ── JSON response helpers ───────────────────────────────

function json(res: ServerResponse, status: number, body: unknown): void {
  const text = JSON.stringify(body);
  res.writeHead(status, { "Content-Type": "application/json" });
  res.end(text);
}

function sse(res: ServerResponse, frames: string): void {
  res.writeHead(200, { "Content-Type": "text/event-stream" });
  res.end(frames);
}

function errorEnvelope(
  res: ServerResponse,
  status: number,
  code: string,
  message: string,
  stage?: string,
): void {
  json(res, status, { error: { code, message, ...(stage ? { stage } : {}) } });
}

// ── Route parsing ───────────────────────────────────────

function parsePath(url: string): { route: string; runId?: string } {
  const clean = url.split("?")[0] ?? "";
  // Strip /api prefix
  const withoutApi = clean.startsWith("/api") ? clean.slice(4) : clean;

  // /renders/:run_id/events
  let m = withoutApi.match(/^\/renders\/([^/]+)\/events$/);
  if (m) return { route: "events", runId: m[1] };

  // /renders/:run_id/output
  m = withoutApi.match(/^\/renders\/([^/]+)\/output$/);
  if (m) return { route: "output", runId: m[1] };

  // /renders/:run_id/output/meta
  m = withoutApi.match(/^\/renders\/([^/]+)\/output\/meta$/);
  if (m) return { route: "output-meta", runId: m[1] };

  // /renders/:run_id/cancel
  m = withoutApi.match(/^\/renders\/([^/]+)\/cancel$/);
  if (m) return { route: "cancel", runId: m[1] };

  // /renders/:run_id/retry
  m = withoutApi.match(/^\/renders\/([^/]+)\/retry$/);
  if (m) return { route: "retry", runId: m[1] };

  // /renders/:run_id/progress
  m = withoutApi.match(/^\/renders\/([^/]+)\/progress$/);
  if (m) return { route: "progress", runId: m[1] };

  // /renders/:run_id/view
  m = withoutApi.match(/^\/renders\/([^/]+)\/view$/);
  if (m) return { route: "view", runId: m[1] };

  // /renders/:run_id
  m = withoutApi.match(/^\/renders\/([^/]+)$/);
  if (m) return { route: "detail", runId: m[1] };

  // /renders
  if (withoutApi === "/renders") return { route: "renders" };
  // /inspect
  if (withoutApi === "/inspect") return { route: "inspect" };
  // /health
  if (withoutApi === "/health") return { route: "health" };
  // /config
  if (withoutApi === "/config") return { route: "config" };

  return { route: "unknown" };
}

function readBody(req: IncomingMessage): Promise<string> {
  return new Promise((resolve, reject) => {
    const chunks: Buffer[] = [];
    req.on("data", (c: Buffer) => chunks.push(c));
    req.on("end", () => resolve(Buffer.concat(chunks).toString("utf8")));
    req.on("error", reject);
  });
}

// ── State store ─────────────────────────────────────────

const runs: Map<string, RunState> = new Map();
let runCounter = 0;

function resetRuns(): void {
  runs.clear();
  runCounter = 0;
}

function nextRunId(): string {
  runCounter += 1;
  return `run-${runCounter}`;
}

// ── Main factory ────────────────────────────────────────

export interface MockServerHandle {
  readonly baseUrl: string;
  readonly url: string;
  close(): Promise<void>;
}

export function createMockServer(): Promise<MockServerHandle> {
  const server: Server = createServer(async (req, res) => {
    const { route, runId } = parsePath(req.url ?? "");

    try {
      switch (route) {
        case "health":
          return json(res, 200, { status: "ok", state: "idle" });

        case "config":
          return json(res, 200, {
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
          });

        case "inspect": {
          const body = await readBody(req);
          const parsed = JSON.parse(body) as { input_path: string };
          if (!parsed.input_path) {
            return errorEnvelope(
              res,
              400,
              "INVALID_INPUT",
              "input_path must be a non-empty string",
            );
          }
          return json(res, 200, {
            valid: true,
            summary: { width: 1920, height: 1080 },
            layer_count: 2,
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
            ],
          });
        }

        case "renders": {
          if (req.method === "GET") {
            return json(res, 200, {
              items: [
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
              ],
            });
          }
          const body = await readBody(req);
          const parsed = JSON.parse(body) as {
            input_path: string;
            output_path?: string | null;
          };
          if (!parsed.input_path) {
            return errorEnvelope(
              res,
              400,
              "INVALID_INPUT",
              "input_path is required",
            );
          }
          const id = nextRunId();
          const run: RunState = {
            runId: id,
            state: "validating",
            inputPath: parsed.input_path,
            outputPath: parsed.output_path ?? null,
            videoPath: null,
            sizeBytes: null,
            stage: "validating",
            progress: 0,
            cancelled: false,
          };
          runs.set(id, run);
          return json(res, 200, {
            run_id: id,
            state: "validating",
            input_path: parsed.input_path,
          });
        }

        case "output": {
          const buf = Buffer.from("fake-mp4-bytes");
          // Content-Disposition is intentionally unused by getOutput
          // (filename is defaulted in the orchestrator); it documents the real server.
          res.writeHead(200, {
            "Content-Type": "video/mp4",
            "Content-Disposition": 'attachment; filename="test.mp4"',
            "Content-Length": buf.length,
          });
          return res.end(buf);
        }

        case "detail": {
          if (!runId)
            return errorEnvelope(res, 404, "RUN_NOT_FOUND", "Run not found");
          const run = runs.get(runId);
          if (!run)
            return errorEnvelope(res, 404, "RUN_NOT_FOUND", "Run not found");
          return json(res, 200, {
            run_id: run.runId,
            state: run.state,
            input_path: run.inputPath,
            video_path: run.videoPath,
            scripting_manifest_path: null,
            animator_manifest_path: null,
            total_frames: 100,
            fps: 30,
            error: null,
          });
        }

        case "progress": {
          if (!runId)
            return errorEnvelope(res, 404, "RUN_NOT_FOUND", "Run not found");
          const run = runs.get(runId);
          if (!run)
            return errorEnvelope(res, 404, "RUN_NOT_FOUND", "Run not found");
          return json(res, 200, {
            run_id: run.runId,
            stage: run.stage,
            current: run.progress,
            total: 100,
            percent: run.progress,
            message: `Stage: ${run.stage}`,
          });
        }

        case "view": {
          if (!runId)
            return errorEnvelope(res, 404, "RUN_NOT_FOUND", "Run not found");
          const run = runs.get(runId);
          if (!run)
            return errorEnvelope(res, 404, "RUN_NOT_FOUND", "Run not found");
          return json(res, 200, {
            run_id: run.runId,
            stage: run.stage,
            progress: run.progress,
            output_path: run.outputPath,
            error: null,
          });
        }

        case "output-meta": {
          if (!runId)
            return errorEnvelope(res, 404, "RUN_NOT_FOUND", "Run not found");
          const run = runs.get(runId);
          if (!run)
            return errorEnvelope(res, 404, "RUN_NOT_FOUND", "Run not found");
          return json(res, 200, {
            available: run.videoPath !== null,
            video_path: run.videoPath,
            size_bytes: run.sizeBytes,
            state: run.state,
          });
        }

        case "cancel": {
          if (!runId)
            return errorEnvelope(res, 404, "RUN_NOT_FOUND", "Run not found");
          const run = runs.get(runId);
          if (!run)
            return errorEnvelope(res, 404, "RUN_NOT_FOUND", "Run not found");
          if (run.state === "completed" || run.state === "failed") {
            return json(res, 200, { cancelled: false });
          }
          run.cancelled = true;
          run.state = "cancelled";
          run.stage = "cancelled";
          return json(res, 200, { cancelled: true });
        }

        case "retry": {
          if (!runId)
            return errorEnvelope(res, 404, "RUN_NOT_FOUND", "Run not found");
          const existing = runs.get(runId);
          if (!existing)
            return errorEnvelope(res, 404, "RUN_NOT_FOUND", "Run not found");
          if (
            existing.state !== "failed" &&
            existing.state !== "cancelled" &&
            existing.state !== "completed"
          ) {
            return errorEnvelope(
              res,
              409,
              "ACTIVE_JOB_CONFLICT",
              "Run is active, cannot retry",
            );
          }
          const newId = nextRunId();
          const newRun: RunState = {
            runId: newId,
            state: "validating",
            inputPath: existing.inputPath,
            outputPath: existing.outputPath,
            videoPath: null,
            sizeBytes: null,
            stage: "validating",
            progress: 0,
            cancelled: false,
          };
          runs.set(newId, newRun);
          return json(res, 200, {
            run_id: newId,
            state: "validating",
            input_path: newRun.inputPath,
          });
        }

        case "events": {
          if (!runId)
            return errorEnvelope(res, 404, "RUN_NOT_FOUND", "Run not found");
          const run = runs.get(runId);
          if (!run)
            return errorEnvelope(res, 404, "RUN_NOT_FOUND", "Run not found");

          // Simulate a complete render lifecycle via SSE
          run.stage = "validating";
          run.progress = 0;
          run.state = "running";
          run.videoPath = run.outputPath ?? `/output/${run.runId}.mp4`;
          run.sizeBytes = 2048;

          const frames =
            `retry: 1000\n\n` +
            stateFrame("validating", run.runId, false) +
            progressFrame(
              run.runId,
              "validating",
              0,
              100,
              0,
              "Starting render",
            ) +
            progressFrame(
              run.runId,
              "animating",
              50,
              100,
              50,
              "Animating layers",
            ) +
            progressFrame(
              run.runId,
              "encoding",
              90,
              100,
              90,
              "Encoding video",
            ) +
            stateFrame("completed", run.runId, true) +
            terminalFrame(run.runId, "completed", run.inputPath, run.videoPath);

          // Complete the run state for subsequent fetchResult calls
          run.stage = "completed";
          run.progress = 100;
          run.state = "completed";

          return sse(res, frames);
        }

        default:
          return errorEnvelope(res, 404, "NOT_FOUND", "Route not found");
      }
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "Internal server error";
      return errorEnvelope(res, 500, "INTERNAL_ERROR", message);
    }
  });

  return new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => {
      const addr = server.address() as AddressInfo;
      const url = `http://127.0.0.1:${addr.port}/api`;
      resolve({
        baseUrl: url,
        url,
        close: () =>
          new Promise<void>((done, reject) => {
            server.close((err) => (err ? reject(err) : done()));
          }),
      });
    });
  });
}

export { resetRuns };
