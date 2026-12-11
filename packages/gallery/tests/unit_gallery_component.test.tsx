/**
 * Unit tests for GallerySurface: renders featured/recent from props,
 * opens video player modal, and invokes action callbacks.
 * AES103 prefix: unit_
 */

import { createElement } from "react";
import { render, screen, within, fireEvent, act } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import {
  GallerySurface,
  type GallerySurfaceProps,
} from "../src/surface_gallery_component";
import { makeFeatured, makeItem } from "./fixture_gallery";

const noop = () => {};
const downloadNoop = async () => {};

function renderGallery(overrides: Partial<GallerySurfaceProps> = {}) {
  const props: GallerySurfaceProps = {
    featured: null,
    recent: [],
    completedCount: 0,
    onPlay: noop,
    onDownload: downloadNoop,
    onRefresh: noop,
    ...overrides,
  };
  return render(createElement(GallerySurface, props));
}

describe("GallerySurface — empty state", () => {
  it("renders empty panel when no featured or recent items", () => {
    renderGallery();
    expect(
      screen.getByRole("status", { name: "No completed renders" }),
    ).toBeInTheDocument();
    expect(screen.getByText("No completed renders yet")).toBeInTheDocument();
  });

  it("renders Refresh button in empty state", async () => {
    const onRefresh = vi.fn();
    renderGallery({ onRefresh });
    const btn = screen.getByRole("button", { name: "Refresh" });
    await userEvent.click(btn);
    expect(onRefresh).toHaveBeenCalledOnce();
  });
});

describe("GallerySurface — loading state", () => {
  it("renders loading panel when loading is true", () => {
    renderGallery({ loading: true });
    expect(
      screen.getByRole("status", { name: "Loading renders" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Loading renders...")).toBeInTheDocument();
  });
});

describe("GallerySurface — featured card", () => {
  it("renders featured card with title and path", () => {
    const featured = makeFeatured();
    renderGallery({ featured, completedCount: 1 });
    const section = screen.getByRole("region", { name: "Featured render" });
    expect(section).toHaveTextContent("Test Hoodie");
    expect(section).toHaveTextContent("hoodie.psd");
  });

  it("renders Play Video button in featured card and handles click", async () => {
    const onPlay = vi.fn();
    const featured = makeFeatured();
    renderGallery({ featured, completedCount: 1, onPlay });
    const playBtn = screen.getByRole("button", { name: /Play Video/i });
    expect(playBtn).toBeInTheDocument();
    await userEvent.click(playBtn);
    expect(onPlay).toHaveBeenCalledWith("feat-1");
  });

  it("renders Download button in featured card and handles click", async () => {
    const onDownload = vi.fn(async () => {});
    const featured = makeFeatured();
    renderGallery({ featured, completedCount: 1, onDownload });
    const downloadBtn = screen.getByRole("button", { name: /Download/i });
    expect(downloadBtn).toBeInTheDocument();
    await userEvent.click(downloadBtn);
    expect(onDownload).toHaveBeenCalledWith("feat-1");
  });
});

describe("GallerySurface — recent grid", () => {
  it("renders recent items with title and meta", () => {
    const recent = [
      makeItem({ id: "r1", title: "Bomber" }),
      makeItem({ id: "r2", title: "Denim" }),
    ];
    renderGallery({ featured: makeFeatured(), recent, completedCount: 3 });
    expect(screen.getByText("Bomber")).toBeInTheDocument();
    expect(screen.getByText("Denim")).toBeInTheDocument();
  });

  it("filters recent items by search query", async () => {
    const recent = [
      makeItem({ id: "r1", title: "Bomber Jacket" }),
      makeItem({ id: "r2", title: "Denim Jacket" }),
    ];
    renderGallery({ featured: makeFeatured(), recent, completedCount: 3 });
    const input = screen.getByPlaceholderText("Search renders...");
    await userEvent.type(input, "Bomber");
    expect(screen.getByText("Bomber Jacket")).toBeInTheDocument();
    expect(screen.queryByText("Denim Jacket")).not.toBeInTheDocument();
  });

  it("shows 0 Files when featured is set but recent is empty", () => {
    renderGallery({ featured: makeFeatured(), recent: [], completedCount: 1 });
    expect(
      screen.getByRole("region", { name: "Featured render" }),
    ).toBeInTheDocument();
    expect(screen.getByText("0 Files")).toBeInTheDocument();
  });

  it("shows completed count in page head", () => {
    renderGallery({
      featured: makeFeatured(),
      recent: [makeItem()],
      completedCount: 7,
    });
    expect(screen.getByText("7 Completed")).toBeInTheDocument();
  });
});

describe("GallerySurface — action callbacks", () => {
  it("invokes onPlay when play button is clicked on recent card", async () => {
    const onPlay = vi.fn();
    const recent = [makeItem({ id: "r1", title: "Bomber" })];
    renderGallery({
      featured: makeFeatured(),
      recent,
      completedCount: 2,
      onPlay,
    });
    const btn = screen.getByRole("button", { name: "Play Bomber" });
    await userEvent.click(btn);
    expect(onPlay).toHaveBeenCalledWith("r1");
  });

  it("invokes onDownload when download button is clicked on recent card", async () => {
    const onDownload = vi.fn(async () => {});
    const recent = [makeItem({ id: "r1", title: "Bomber" })];
    renderGallery({
      featured: makeFeatured(),
      recent,
      completedCount: 2,
      onDownload,
    });
    const btn = screen.getByRole("button", { name: "Download Bomber" });
    await userEvent.click(btn);
    expect(onDownload).toHaveBeenCalledWith("r1");
  });
});

describe("GallerySurface — video player modal", () => {
  it("opens modal when play is clicked on a recent card", async () => {
    const recent = [makeItem({ id: "r1", title: "Bomber" })];
    renderGallery({ featured: makeFeatured(), recent, completedCount: 2 });
    const playBtn = screen.getByRole("button", { name: "Play Bomber" });
    await userEvent.click(playBtn);
    expect(
      screen.getByRole("dialog", { name: /Preview video: Bomber/i }),
    ).toBeInTheDocument();
  });

  it("renders a loading spinner when videoUrl is absent", async () => {
    const recent = [makeItem({ id: "r1", title: "Bomber" })];
    renderGallery({ featured: makeFeatured(), recent, completedCount: 2 });
    const playBtn = screen.getByRole("button", { name: "Play Bomber" });
    await userEvent.click(playBtn);
    const dialog = screen.getByRole("dialog");
    expect(
      within(dialog).getByTestId("gallery-video-loading"),
    ).toBeInTheDocument();
    expect(within(dialog).queryByRole("video")).not.toBeInTheDocument();
  });

  it("renders <video> element when videoUrl is present", async () => {
    const recent = [
      makeItem({
        id: "r1",
        title: "Bomber",
        videoUrl: "blob:http://localhost/test",
      }),
    ];
    renderGallery({ featured: makeFeatured(), recent, completedCount: 2 });
    const playBtn = screen.getByRole("button", { name: "Play Bomber" });
    await userEvent.click(playBtn);
    const dialog = screen.getByRole("dialog");
    const video = dialog.querySelector("video") as HTMLVideoElement;
    expect(video).toBeInTheDocument();
    expect(video.src).toBe("blob:http://localhost/test");
    expect(video.controls).toBe(true);
    expect(video.autoplay).toBe(true);
  });

  it("updates from placeholder to <video> when videoUrl arrives after play click", async () => {
    const { rerender } = renderGallery({
      featured: makeFeatured(),
      recent: [makeItem({ id: "r1", title: "Bomber", videoUrl: undefined })],
      completedCount: 2,
    });
    const playBtn = screen.getByRole("button", { name: "Play Bomber" });
    await userEvent.click(playBtn);

    const dialog = screen.getByRole("dialog");
    expect(
      within(dialog).getByTestId("gallery-video-loading"),
    ).toBeInTheDocument();
    expect(dialog.querySelector("video")).toBeNull();

    // Simulate lazy videoUrl resolution prop update
    rerender(
      createElement(GallerySurface, {
        featured: makeFeatured(),
        recent: [
          makeItem({
            id: "r1",
            title: "Bomber",
            videoUrl: "blob:http://localhost/resolved",
          }),
        ],
        completedCount: 2,
        onPlay: noop,
        onDownload: downloadNoop,
        onRefresh: noop,
      }),
    );

    const video = dialog.querySelector("video") as HTMLVideoElement;
    expect(video).toBeInTheDocument();
    expect(video.src).toBe("blob:http://localhost/resolved");
    expect(video.controls).toBe(true);
    expect(video.autoplay).toBe(true);
  });

  it("invokes onClose callback when modal is closed", async () => {
    const onClose = vi.fn();
    const recent = [makeItem({ id: "r1", title: "Bomber" })];
    renderGallery({
      featured: makeFeatured(),
      recent,
      completedCount: 2,
      onClose,
    });
    await userEvent.click(screen.getByRole("button", { name: "Play Bomber" }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    await userEvent.click(
      screen.getByRole("button", { name: "Close video player" }),
    );
    expect(onClose).toHaveBeenCalledOnce();
  });

  it("closes modal when clicking backdrop overlay", async () => {
    const recent = [makeItem({ id: "r1", title: "Bomber" })];
    renderGallery({ featured: makeFeatured(), recent, completedCount: 2 });
    await userEvent.click(screen.getByRole("button", { name: "Play Bomber" }));
    const dialog = screen.getByRole("dialog");
    expect(dialog).toBeInTheDocument();
    await userEvent.click(dialog);
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("invokes onDownload when modal download button is clicked", async () => {
    const onDownload = vi.fn(async () => {});
    const recent = [makeItem({ id: "r1", title: "Bomber" })];
    renderGallery({
      featured: makeFeatured(),
      recent,
      completedCount: 2,
      onDownload,
    });
    await userEvent.click(screen.getByRole("button", { name: "Play Bomber" }));
    const dialog = screen.getByRole("dialog");
    const downloadBtn = within(dialog).getByRole("button", {
      name: /Download MP4/i,
    });
    await userEvent.click(downloadBtn);
    expect(onDownload).toHaveBeenCalledWith("r1");
  });

  it("closes modal via Close button", async () => {
    const recent = [makeItem({ id: "r1", title: "Bomber" })];
    renderGallery({ featured: makeFeatured(), recent, completedCount: 2 });
    await userEvent.click(screen.getByRole("button", { name: "Play Bomber" }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    await userEvent.click(
      screen.getByRole("button", { name: "Close video player" }),
    );
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("closes modal on Escape key", async () => {
    const recent = [makeItem({ id: "r1", title: "Bomber" })];
    renderGallery({ featured: makeFeatured(), recent, completedCount: 2 });
    await userEvent.click(screen.getByRole("button", { name: "Play Bomber" }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    await userEvent.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("moves focus into the dialog on open and restores it on close", async () => {
    const recent = [makeItem({ id: "r1", title: "Bomber" })];
    renderGallery({ featured: makeFeatured(), recent, completedCount: 2 });
    const playBtn = screen.getByRole("button", { name: "Play Bomber" });
    await userEvent.click(playBtn);

    const dialog = screen.getByRole("dialog");
    // Focus moved into the dialog (close button is first focusable).
    expect(dialog.contains(document.activeElement)).toBe(true);

    await userEvent.click(
      screen.getByRole("button", { name: "Close video player" }),
    );
    // Focus restored to the element that opened the modal.
    expect(document.activeElement).toBe(playBtn);
  });

  it("traps Tab within the dialog", async () => {
    const recent = [makeItem({ id: "r1", title: "Bomber" })];
    renderGallery({ featured: makeFeatured(), recent, completedCount: 2 });
    await userEvent.click(screen.getByRole("button", { name: "Play Bomber" }));

    const dialog = screen.getByRole("dialog");
    const focusables = Array.from(
      dialog.querySelectorAll<HTMLElement>(
        'button, [href], video, [tabindex]:not([tabindex="-1"])',
      ),
    );
    expect(focusables.length).toBeGreaterThan(1);
    const last = focusables[focusables.length - 1];

    // Tab from the last focusable wraps to the first.
    last.focus();
    await userEvent.tab();
    expect(document.activeElement).toBe(focusables[0]);
    expect(dialog.contains(document.activeElement)).toBe(true);

    // Shift+Tab from the first focusable wraps to the last.
    const first = focusables[0];
    first.focus();
    await userEvent.tab({ shift: true });
    expect(document.activeElement).toBe(last);
    expect(dialog.contains(document.activeElement)).toBe(true);
  });
});

describe("GallerySurface — error state", () => {
  it("renders error panel with role=alert instead of the empty panel", () => {
    renderGallery({
      error: { code: "E_LOAD", message: "Network unreachable" },
    });
    const alert = screen.getByRole("alert", { name: "Gallery load error" });
    expect(alert).toBeInTheDocument();
    expect(
      within(alert).getByText("Could not load renders"),
    ).toBeInTheDocument();
    expect(within(alert).getByText("E_LOAD")).toBeInTheDocument();
    expect(within(alert).getByText("Network unreachable")).toBeInTheDocument();
    // The empty panel must not render for an error.
    expect(
      screen.queryByRole("status", { name: "No completed renders" }),
    ).not.toBeInTheDocument();
  });

  it("wires the error retry button to onRefresh", async () => {
    const onRefresh = vi.fn();
    renderGallery({ error: { message: "boom" }, onRefresh });
    await userEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(onRefresh).toHaveBeenCalledOnce();
  });

  it("falls back to a generic message when none is provided", () => {
    renderGallery({ error: { code: "E_X" } });
    expect(screen.getByText("Please try again.")).toBeInTheDocument();
  });
});

describe("GallerySurface — search empty-result state", () => {
  it("shows no-match status and Clear Search resets the query", async () => {
    renderGallery({
      featured: makeFeatured(),
      recent: [makeItem({ id: "r1", title: "Bomber" })],
      completedCount: 1,
    });
    const input = screen.getByPlaceholderText("Search renders...");
    await userEvent.type(input, "zzz");
    expect(screen.getByText(/No renders match/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Clear Search" }));
    expect(screen.getByText("Bomber")).toBeInTheDocument();
    expect(screen.queryByText(/No renders match/)).not.toBeInTheDocument();
  });
});

describe("GallerySurface — grid/list view toggle", () => {
  it("toggles aria-pressed and switches the grid class", async () => {
    renderGallery({
      featured: makeFeatured(),
      recent: [makeItem({ id: "r1", title: "Bomber" })],
      completedCount: 1,
    });
    const gridBtn = screen.getByRole("button", { name: "Grid" });
    const listBtn = screen.getByRole("button", { name: "List" });
    expect(gridBtn).toHaveAttribute("aria-pressed", "true");
    expect(listBtn).toHaveAttribute("aria-pressed", "false");

    await userEvent.click(listBtn);
    expect(listBtn).toHaveAttribute("aria-pressed", "true");
    expect(gridBtn).toHaveAttribute("aria-pressed", "false");
    expect(document.querySelector(".pt-gallery-grid-list")).toBeInTheDocument();

    await userEvent.click(gridBtn);
    expect(gridBtn).toHaveAttribute("aria-pressed", "true");
    expect(document.querySelector(".pt-gallery-grid-list")).toBeNull();
  });
});

describe("GallerySurface — download toast", () => {
  it("shows the toast then clears it after 3s", () => {
    vi.useFakeTimers();
    try {
      renderGallery({
        featured: makeFeatured(),
        recent: [makeItem({ id: "r1", title: "Bomber" })],
        completedCount: 2,
      });
      // fireEvent is synchronous, so it works under fake timers.
      act(() => {
        fireEvent.click(
          screen.getByRole("button", { name: "Download Bomber" }),
        );
      });
      const toast = screen.getByRole("status");
      expect(toast).toHaveTextContent("Downloading Bomber.mp4");
      act(() => {
        vi.advanceTimersByTime(3000);
      });
      expect(screen.queryByRole("status")).not.toBeInTheDocument();
    } finally {
      vi.useRealTimers();
    }
  });

  it("clears the toast on unmount and does not fire post-unmount updates", () => {
    vi.useFakeTimers();
    try {
      const { unmount } = renderGallery({
        featured: makeFeatured(),
        recent: [makeItem({ id: "r1", title: "Bomber" })],
        completedCount: 2,
      });
      act(() => {
        fireEvent.click(
          screen.getByRole("button", { name: "Download Bomber" }),
        );
      });
      expect(screen.getByText(/Downloading Bomber.mp4/i)).toBeInTheDocument();
      unmount();
      // Timer must be cleared: advancing fake timers must not post-unmount update.
      expect(() => act(() => vi.advanceTimersByTime(10000))).not.toThrow();
    } finally {
      vi.useRealTimers();
    }
  });
});
