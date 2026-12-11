/**
 * Unit tests for the PSD upload capability.
 *
 * Covers: FormData construction, non-PSD rejection, orchestrator dispatch,
 * convenience wrapper, and the no-file sentinel case.
 *
 * AES103 prefix: unit_
 */

import { describe, expect, it, vi } from "vitest";
import { ClientUpload } from "../src/capabilities_client_upload.js";
import { ClientOrchestrator } from "../src/agent_client_orchestrator.js";
import { ClientError } from "../../shared/src/client/taxonomy_client_error.js";
import type { IClientTransportProtocol } from "../../shared/src/client/contract_client_protocol.js";
import type {
  ClientExecuteOutput,
  ClientRoutePathVO,
} from "../../shared/src/client/taxonomy_client_vo.js";

describe("ClientUpload", () => {
  it("posts multipart FormData to ROUTE_UPLOAD", async () => {
    const mockPost = vi
      .fn()
      .mockResolvedValue({ path: "/ws/uploads/uuid.psd" });
    const mockTransport: IClientTransportProtocol = {
      get: vi.fn(),
      post: mockPost,
    };

    const upload = new ClientUpload({ transport: mockTransport });
    const file = new File(["psd-bytes"], "design.psd");
    const result = await upload.uploadFile(file);

    expect(mockPost).toHaveBeenCalledOnce();
    const [path, body] = mockPost.mock.calls[0] as [
      ClientRoutePathVO,
      FormData,
      AbortSignal | undefined,
    ];
    expect(path.value).toBe("/upload");
    expect(body).toBeInstanceOf(FormData);
    expect((body as FormData).get("file")).toBe(file);
    expect(result.path).toBe("/ws/uploads/uuid.psd");
  });

  it("throws ClientError for non-PSD filenames", async () => {
    const mockTransport: IClientTransportProtocol = {
      get: vi.fn(),
      post: vi.fn(),
    };
    const upload = new ClientUpload({ transport: mockTransport });

    await expect(
      upload.uploadFile(new File(["hello"], "notes.txt")),
    ).rejects.toThrow(ClientError);
  });

  it("allows uppercase .PSD extension", async () => {
    const mockPost = vi
      .fn()
      .mockResolvedValue({ path: "/ws/uploads/uuid.psd" });
    const mockTransport: IClientTransportProtocol = {
      get: vi.fn(),
      post: mockPost,
    };
    const upload = new ClientUpload({ transport: mockTransport });

    const result = await upload.uploadFile(new File(["psd"], "DESIGN.PSD"));
    expect(result.path).toBe("/ws/uploads/uuid.psd");
  });

  it("rejects files with empty name", async () => {
    const mockTransport: IClientTransportProtocol = {
      get: vi.fn(),
      post: vi.fn(),
    };
    const upload = new ClientUpload({ transport: mockTransport });

    await expect(upload.uploadFile(new File(["data"], ""))).rejects.toThrow(
      ClientError,
    );
  });
});

describe("Orchestrator upload_file dispatch", () => {
  function makeOrchestrator(mockUploadPost: ReturnType<typeof vi.fn>): {
    orchestrator: ClientOrchestrator;
    mockUploadPost: ReturnType<typeof vi.fn>;
  } {
    const orchestrator = new ClientOrchestrator({
      inspect: { inspectPsd: vi.fn() } as never,
      render: {} as never,
      stream: {} as never,
      system: {} as never,
      upload: { uploadFile: mockUploadPost } as never,
    });
    return { orchestrator, mockUploadPost };
  }

  it("execute({operation: 'upload_file', file}) dispatches to upload capability", async () => {
    const { orchestrator, mockUploadPost } = makeOrchestrator(
      vi.fn().mockResolvedValue({ path: "/ws/uploads/uuid.psd" }),
    );
    const file = new File(["psd"], "design.psd");
    const result: ClientExecuteOutput = await orchestrator.execute({
      operation: "upload_file",
      file,
    });
    expect(result.operation).toBe("upload_file");
    expect(result.uploadPath).toEqual({ value: "/ws/uploads/uuid.psd" });
    expect(mockUploadPost).toHaveBeenCalledOnce();
  });

  it("execute({operation: 'upload_file'}) with no file returns empty sentinel", async () => {
    const { orchestrator } = makeOrchestrator(vi.fn());
    const result: ClientExecuteOutput = await orchestrator.execute({
      operation: "upload_file",
    });
    expect(result.operation).toBe("upload_file");
    expect(result.uploadPath).toEqual({ value: "" });
  });

  it("uploadFile convenience wrapper returns {path}", async () => {
    const { orchestrator } = makeOrchestrator(
      vi.fn().mockResolvedValue({ path: "/ws/uploads/uuid.psd" }),
    );
    const result = await orchestrator.uploadFile(
      new File(["psd"], "design.psd"),
    );
    expect(result).toEqual({ path: "/ws/uploads/uuid.psd" });
  });
});
