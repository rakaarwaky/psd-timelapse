/**
 * Unit tests for GalleryContainer:
 * exercises listCompletedRuns, mapping to featured/recent,
 * lazy object-URL creation, LRU bounding/eviction, revoke-on-close,
 * error handling paths, and download triggering.
 * AES103 prefix: unit_
 */

import { createElement } from "react";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi, beforeEach, afterEach } from "vitest";

import { GalleryContainer } from "../../root_web_smart_container";
import { ClientProvider } from "../../shell/src/surface_client_hook";
import type { IClientAggregate } from "../../client/src/index";
import type { RenderCompletedVO, RenderDownloadVO } from "../../shared/src/client/taxonomy_client_vo";

describe("GalleryContainer", () => {
  let mockClient: IClientAggregate;
  let createdUrls: string[] = [];
  let revokedUrls: string[] = [];
  let urlCounter = 0;

  beforeEach(() => {
    createdUrls = [];
    revokedUrls = [];
    urlCounter = 0;

    URL.createObjectURL = vi.fn(() => {
      const u = `blob:http://localhost/mock-${++urlCounter}`;
      createdUrls.push(u);
      return u;
    });
    URL.revokeObjectURL = vi.fn((url: string) => {
      revokedUrls.push(url);
    });

    mockClient = {
      inspect: vi.fn(),
      startRender: vi.fn(),
      checkProgress: vi.fn(),
      fetchResult: vi.fn(),
      cancel: vi.fn(),
      retry: vi.fn(),
      watchProgress: vi.fn(() => () => undefined),
      probeHealth: vi.fn(),
      loadConfig: vi.fn(),
      listCompletedRuns: vi.fn(),
      downloadOutput: vi.fn(),
    } as unknown as IClientAggregate;
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  function renderWithClient(client?: IClientAggregate) {
    return render(
      createElement(
        ClientProvider,
        { client: client ?? mockClient, children: createElement(GalleryContainer) },
      ),
    );
  }

  it("renders empty state when no client is provided", async () => {
    render(createElement(GalleryContainer));
    await waitFor(() => {
      expect(screen.getByRole("status", { name: "No completed renders" })).toBeInTheDocument();
    });
  });

  it("loads completed runs, maps featured and recent without duplicating featured in recent", async () => {
    const runs: RenderCompletedVO[] = [
      {
        runId: "run-1",
        inputPath: "/workspace/hoodie.psd",
        state: "completed",
        durationSeconds: 12,
      },
      {
        runId: "run-2",
        inputPath: "/workspace/bomber.psd",
        state: "completed",
        durationSeconds: 18,
      },
    ];
    vi.mocked(mockClient.listCompletedRuns).mockResolvedValueOnce(runs);

    renderWithClient();

    // Featured section shows hoodie
    await waitFor(() => {
      expect(screen.getByRole("region", { name: "Featured render" })).toHaveTextContent("hoodie");
    });

    // Recent section shows bomber
    expect(screen.getByText("bomber")).toBeInTheDocument();

    // Verify hoodie is in featured and bomber is in recent
    const featuredSection = screen.getByRole("region", { name: "Featured render" });
    expect(within(featuredSection).getByText("hoodie")).toBeInTheDocument();
    expect(within(featuredSection).queryByText("bomber")).not.toBeInTheDocument();

    const recentSection = screen.getByRole("region", { name: "Recent renders" });
    expect(within(recentSection).getByText("bomber")).toBeInTheDocument();
    expect(within(recentSection).queryByText("hoodie")).not.toBeInTheDocument();
  });

  it("handles listCompletedRuns rejection gracefully", async () => {
    vi.mocked(mockClient.listCompletedRuns).mockRejectedValueOnce(new Error("Network error"));
    renderWithClient();

    await waitFor(() => {
      expect(screen.getByRole("status", { name: "No completed renders" })).toBeInTheDocument();
    });
  });

  it("lazily downloads output on play and resolves videoUrl", async () => {
    const runs: RenderCompletedVO[] = [
      {
        runId: "run-1",
        inputPath: "/workspace/hoodie.psd",
        state: "completed",
        durationSeconds: 10,
      },
    ];
    vi.mocked(mockClient.listCompletedRuns).mockResolvedValueOnce(runs);
    const mockBlob = new Blob(["video-content"], { type: "video/mp4" });
    vi.mocked(mockClient.downloadOutput).mockResolvedValueOnce({
      blob: mockBlob,
      filename: "hoodie.mp4",
      sizeBytes: 13,
    });

    renderWithClient();

    await waitFor(() => {
      expect(screen.getByRole("button", { name: /Play Video/i })).toBeInTheDocument();
    });

    await userEvent.click(screen.getByRole("button", { name: /Play Video/i }));

    await waitFor(() => {
      const video = screen.getByRole("dialog").querySelector("video") as HTMLVideoElement;
      expect(video).toBeInTheDocument();
      expect(video.src).toBe(createdUrls[0]);
    });
    expect(mockClient.downloadOutput).toHaveBeenCalledWith("run-1");
  });

  it("handles downloadOutput error gracefully without crashing", async () => {
    const runs: RenderCompletedVO[] = [
      {
        runId: "run-1",
        inputPath: "/workspace/hoodie.psd",
        state: "completed",
        durationSeconds: 10,
      },
    ];
    vi.mocked(mockClient.listCompletedRuns).mockResolvedValueOnce(runs);
    vi.mocked(mockClient.downloadOutput).mockRejectedValueOnce(new Error("Download failed"));

    renderWithClient();

    await waitFor(() => {
      expect(screen.getByRole("button", { name: /Play Video/i })).toBeInTheDocument();
    });

    await userEvent.click(screen.getByRole("button", { name: /Play Video/i }));

    const dialog = screen.getByRole("dialog");
    expect(dialog).toBeInTheDocument();
    // Modal stays on placeholder preview
    expect(dialog.querySelector("video")).toBeNull();
  });

  it("revokes object-URLs when modal is closed", async () => {
    const runs: RenderCompletedVO[] = [
      {
        runId: "run-1",
        inputPath: "/workspace/hoodie.psd",
        state: "completed",
        durationSeconds: 10,
      },
    ];
    vi.mocked(mockClient.listCompletedRuns).mockResolvedValueOnce(runs);
    vi.mocked(mockClient.downloadOutput).mockResolvedValueOnce({
      blob: new Blob(["video"]),
      filename: "hoodie.mp4",
      sizeBytes: 5,
    });

    renderWithClient();

    await waitFor(() => {
      expect(screen.getByRole("button", { name: /Play Video/i })).toBeInTheDocument();
    });

    await userEvent.click(screen.getByRole("button", { name: /Play Video/i }));

    await waitFor(() => {
      expect(screen.getByRole("dialog").querySelector("video")).toBeInTheDocument();
    });

    expect(createdUrls).toHaveLength(1);
    expect(revokedUrls).toHaveLength(0);

    // Close the modal
    await userEvent.click(screen.getByRole("button", { name: "Close video player" }));

    expect(revokedUrls).toContain(createdUrls[0]);
  });

  it("bounds concurrent object-URLs to 2 and evicts the oldest", async () => {
    const runs: RenderCompletedVO[] = [
      { runId: "r1", inputPath: "/a.psd", state: "completed", durationSeconds: 5 },
      { runId: "r2", inputPath: "/b.psd", state: "completed", durationSeconds: 5 },
      { runId: "r3", inputPath: "/c.psd", state: "completed", durationSeconds: 5 },
    ];
    vi.mocked(mockClient.listCompletedRuns).mockResolvedValueOnce(runs);
    vi.mocked(mockClient.downloadOutput).mockImplementation(async (id: string): Promise<RenderDownloadVO> => ({
      blob: new Blob([id]),
      filename: `${id}.mp4`,
      sizeBytes: 10,
    }));

    renderWithClient();

    await waitFor(() => {
      expect(screen.getByRole("button", { name: "Play b" })).toBeInTheDocument();
    });

    // Play r1
    await userEvent.click(screen.getByRole("button", { name: /Play Video/i }));
    await waitFor(() => expect(createdUrls).toHaveLength(1));

    // Play r2
    await userEvent.click(screen.getByRole("button", { name: "Play b" }));
    await waitFor(() => expect(createdUrls).toHaveLength(2));
    expect(revokedUrls).toHaveLength(0);

    // Play r3 -> exceeds bound of 2, oldest (r1) evicted and revoked
    await userEvent.click(screen.getByRole("button", { name: "Play c" }));
    await waitFor(() => expect(createdUrls).toHaveLength(3));
    expect(revokedUrls).toContain(createdUrls[0]);
  });

  it("revokes all active object-URLs on unmount", async () => {
    const runs: RenderCompletedVO[] = [
      { runId: "r1", inputPath: "/a.psd", state: "completed", durationSeconds: 5 },
    ];
    vi.mocked(mockClient.listCompletedRuns).mockResolvedValueOnce(runs);
    vi.mocked(mockClient.downloadOutput).mockResolvedValueOnce({
      blob: new Blob(["video"]),
      filename: "a.mp4",
      sizeBytes: 5,
    });

    const { unmount } = renderWithClient();

    await waitFor(() => {
      expect(screen.getByRole("button", { name: /Play Video/i })).toBeInTheDocument();
    });

    await userEvent.click(screen.getByRole("button", { name: /Play Video/i }));
    await waitFor(() => expect(createdUrls).toHaveLength(1));

    unmount();

    expect(revokedUrls).toContain(createdUrls[0]);
  });
});
