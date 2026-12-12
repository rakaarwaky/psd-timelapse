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

import { GalleryContainer } from "../../root_web_gallery_container";
import { ClientProvider } from "../../shell/src/surface_client_hook";
import type { IClientAggregate } from "../../client/src/index";
import type {
  ClientExecuteInput,
  ClientExecuteOutput,
} from "../../shared/src/client/taxonomy_client_vo";
import { makeCompletedRun } from "./fixture_gallery";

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
      execute: vi.fn(async (input: { operation: string }) => {
        switch (input.operation) {
          case "list_completed_runs":
            return { operation: "list_completed_runs", completedRuns: [] };
          case "download_output":
            return { operation: "download_output", download: undefined };
          case "watch_progress":
            return {
              operation: "watch_progress",
              unsubscribe: () => undefined,
            };
          default:
            return { operation: input.operation };
        }
      }),
    } as unknown as IClientAggregate;
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  function renderWithClient(client?: IClientAggregate) {
    return render(
      createElement(ClientProvider, {
        client: client ?? mockClient,
        children: createElement(GalleryContainer),
      }),
    );
  }

  it("renders empty state when no client is provided", async () => {
    render(createElement(GalleryContainer));
    await waitFor(() => {
      expect(
        screen.getByRole("status", { name: "No completed renders" }),
      ).toBeInTheDocument();
    });
  });

  it("loads completed runs, maps featured and recent without duplicating featured in recent", async () => {
    const runs = [
      makeCompletedRun({
        runId: "run-1",
        inputPath: "/workspace/hoodie.psd",
        durationSeconds: 12,
      }),
      makeCompletedRun({
        runId: "run-2",
        inputPath: "/workspace/bomber.psd",
        durationSeconds: 18,
      }),
    ];
    vi.mocked(mockClient.execute).mockResolvedValueOnce({
      operation: "list_completed_runs",
      completedRuns: runs,
    });

    renderWithClient();

    // Featured section shows hoodie
    await waitFor(() => {
      expect(
        screen.getByRole("region", { name: "Featured render" }),
      ).toHaveTextContent("hoodie");
    });

    // Recent section shows bomber
    expect(screen.getByText("bomber")).toBeInTheDocument();

    // Verify hoodie is in featured and bomber is in recent
    const featuredSection = screen.getByRole("region", {
      name: "Featured render",
    });
    expect(within(featuredSection).getByText("hoodie")).toBeInTheDocument();
    expect(
      within(featuredSection).queryByText("bomber"),
    ).not.toBeInTheDocument();

    const recentSection = screen.getByRole("region", {
      name: "Recent renders",
    });
    expect(within(recentSection).getByText("bomber")).toBeInTheDocument();
    expect(within(recentSection).queryByText("hoodie")).not.toBeInTheDocument();

    expect(mockClient.execute).toHaveBeenCalledWith(
      expect.objectContaining({ operation: "list_completed_runs" }),
    );
  });

  it("handles listCompletedRuns rejection by showing error panel", async () => {
    vi.mocked(mockClient.execute).mockRejectedValueOnce(
      new Error("Network error"),
    );
    renderWithClient();

    await waitFor(() => {
      expect(
        screen.getByRole("alert", { name: "Gallery load error" }),
      ).toBeInTheDocument();
    });
  });

  it("lazily downloads output on play and resolves videoUrl", async () => {
    const runs = [
      makeCompletedRun({
        runId: "run-1",
        inputPath: "/workspace/hoodie.psd",
        durationSeconds: 10,
      }),
    ];
    vi.mocked(mockClient.execute)
      .mockResolvedValueOnce({
        operation: "list_completed_runs",
        completedRuns: runs,
      })
      .mockResolvedValueOnce({
        operation: "download_output",
        download: {
          blob: new Blob(["video-content"], { type: "video/mp4" }),
          filename: "hoodie.mp4",
          sizeBytes: 13,
        },
      });

    renderWithClient();

    await waitFor(() => {
      expect(
        screen.getByRole("button", { name: /Play Video/i }),
      ).toBeInTheDocument();
    });

    await userEvent.click(screen.getByRole("button", { name: /Play Video/i }));

    await waitFor(() => {
      const video = screen
        .getByRole("dialog")
        .querySelector("video") as HTMLVideoElement;
      expect(video).toBeInTheDocument();
      expect(video.src).toBe(createdUrls[0]);
    });

    const downloadCalls = vi
      .mocked(mockClient.execute)
      .mock.calls.filter((c) => c[0].operation === "download_output");
    expect(downloadCalls).toHaveLength(1);
    expect(downloadCalls[0][0]).toEqual(
      expect.objectContaining({
        operation: "download_output",
        runId: { value: "run-1" },
      }),
    );
  });

  it("handles downloadOutput error gracefully without crashing", async () => {
    const runs = [
      makeCompletedRun({
        runId: "run-1",
        inputPath: "/workspace/hoodie.psd",
        durationSeconds: 10,
      }),
    ];
    vi.mocked(mockClient.execute)
      .mockResolvedValueOnce({
        operation: "list_completed_runs",
        completedRuns: runs,
      })
      .mockRejectedValueOnce(new Error("Download failed"));

    renderWithClient();

    await waitFor(() => {
      expect(
        screen.getByRole("button", { name: /Play Video/i }),
      ).toBeInTheDocument();
    });

    await userEvent.click(screen.getByRole("button", { name: /Play Video/i }));

    const dialog = screen.getByRole("dialog");
    expect(dialog).toBeInTheDocument();
    // Modal stays on placeholder preview
    expect(dialog.querySelector("video")).toBeNull();
  });

  it("revokes object-URLs when modal is closed", async () => {
    const runs = [
      makeCompletedRun({
        runId: "run-1",
        inputPath: "/workspace/hoodie.psd",
        durationSeconds: 10,
      }),
    ];
    vi.mocked(mockClient.execute)
      .mockResolvedValueOnce({
        operation: "list_completed_runs",
        completedRuns: runs,
      })
      .mockResolvedValueOnce({
        operation: "download_output",
        download: {
          blob: new Blob(["video"]),
          filename: "hoodie.mp4",
          sizeBytes: 5,
        },
      });

    renderWithClient();

    await waitFor(() => {
      expect(
        screen.getByRole("button", { name: /Play Video/i }),
      ).toBeInTheDocument();
    });

    await userEvent.click(screen.getByRole("button", { name: /Play Video/i }));

    await waitFor(() => {
      expect(
        screen.getByRole("dialog").querySelector("video"),
      ).toBeInTheDocument();
    });

    expect(createdUrls).toHaveLength(1);
    expect(revokedUrls).toHaveLength(0);

    // Close the modal
    await userEvent.click(
      screen.getByRole("button", { name: "Close video player" }),
    );

    expect(revokedUrls).toContain(createdUrls[0]);
  });

  it("bounds concurrent object-URLs to 2 and evicts the oldest", async () => {
    const runs = [
      makeCompletedRun({
        runId: "r1",
        inputPath: "/a.psd",
        durationSeconds: 5,
      }),
      makeCompletedRun({
        runId: "r2",
        inputPath: "/b.psd",
        durationSeconds: 5,
      }),
      makeCompletedRun({
        runId: "r3",
        inputPath: "/c.psd",
        durationSeconds: 5,
      }),
    ];
    vi.mocked(mockClient.execute).mockResolvedValueOnce({
      operation: "list_completed_runs",
      completedRuns: runs,
    });

    // Each download_output returns a distinct blob per runId
    const downloadImpl = vi.fn(
      async (_input: ClientExecuteInput): Promise<ClientExecuteOutput> => ({
        operation: "download_output",
        download: {
          blob: new Blob(["video"]),
          filename: "x.mp4",
          sizeBytes: 10,
        },
      }),
    );
    vi.mocked(mockClient.execute).mockImplementation(downloadImpl);

    renderWithClient();

    await waitFor(() => {
      expect(
        screen.getByRole("button", { name: "Play b" }),
      ).toBeInTheDocument();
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
    const runs = [
      makeCompletedRun({
        runId: "r1",
        inputPath: "/a.psd",
        durationSeconds: 5,
      }),
    ];
    vi.mocked(mockClient.execute)
      .mockResolvedValueOnce({
        operation: "list_completed_runs",
        completedRuns: runs,
      })
      .mockResolvedValueOnce({
        operation: "download_output",
        download: {
          blob: new Blob(["video"]),
          filename: "a.mp4",
          sizeBytes: 5,
        },
      });

    const { unmount } = renderWithClient();

    await waitFor(() => {
      expect(
        screen.getByRole("button", { name: /Play Video/i }),
      ).toBeInTheDocument();
    });

    await userEvent.click(screen.getByRole("button", { name: /Play Video/i }));
    await waitFor(() => expect(createdUrls).toHaveLength(1));

    unmount();

    expect(revokedUrls).toContain(createdUrls[0]);
  });
});

// ---------------------------------------------------------------------------
// Queue → Gallery navigation contract (merged plan Item 3 PR 12): a seeded
// sessionStorage.gallery:selectedRunId auto-opens the Play modal once and is
// consumed (key removed) on mount.
// ---------------------------------------------------------------------------

describe("GalleryContainer — initialActiveModalId auto-open (Item 3 PR 12)", () => {
  let mockClient: IClientAggregate;
  let createdUrls: string[] = [];
  let urlCounter = 0;

  beforeEach(() => {
    createdUrls = [];
    urlCounter = 0;
    sessionStorage.clear();

    URL.createObjectURL = vi.fn(() => {
      const u = `blob:http://localhost/auto-${++urlCounter}`;
      createdUrls.push(u);
      return u;
    });
    URL.revokeObjectURL = vi.fn(() => undefined);

    mockClient = {
      execute: vi.fn(async (input: { operation: string }) => {
        if (input.operation === "list_completed_runs") {
          return {
            operation: "list_completed_runs",
            completedRuns: [
              makeCompletedRun({
                runId: "run-9",
                inputPath: "/workspace/auto.psd",
              }),
            ],
          };
        }
        if (input.operation === "download_output") {
          return {
            operation: "download_output",
            download: {
              blob: new Blob(["video"], { type: "video/mp4" }),
              filename: "auto.mp4",
              sizeBytes: 5,
            },
          };
        }
        return { operation: input.operation };
      }),
    } as unknown as IClientAggregate;
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("auto-opens the play modal for the seeded run id and clears the key", async () => {
    sessionStorage.setItem("gallery:selectedRunId", "run-9");

    render(
      createElement(ClientProvider, {
        client: mockClient,
        children: createElement(GalleryContainer),
      }),
    );

    await waitFor(() => {
      expect(screen.getByRole("dialog")).toBeInTheDocument();
    });

    // The modal resolves the video for the seeded run without any click.
    await waitFor(() => {
      const video = screen.getByRole("dialog").querySelector("video");
      expect(video).toBeInTheDocument();
      expect(video?.getAttribute("src")).toBe(createdUrls[0]);
    });

    const downloadCalls = vi
      .mocked(mockClient.execute)
      .mock.calls.filter((c) => c[0].operation === "download_output");
    expect(downloadCalls).toHaveLength(1);
    expect(downloadCalls[0][0]).toEqual(
      expect.objectContaining({
        operation: "download_output",
        runId: { value: "run-9" },
      }),
    );

    // Single-use: the key is consumed on mount.
    expect(sessionStorage.getItem("gallery:selectedRunId")).toBeNull();
  });

  it("does not auto-open any modal when the key is absent", async () => {
    render(
      createElement(ClientProvider, {
        client: mockClient,
        children: createElement(GalleryContainer),
      }),
    );

    await waitFor(() => {
      expect(
        screen.getByRole("button", { name: /Play Video/i }),
      ).toBeInTheDocument();
    });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(
      vi
        .mocked(mockClient.execute)
        .mock.calls.filter((c) => c[0].operation === "download_output"),
    ).toHaveLength(0);
  });
});
