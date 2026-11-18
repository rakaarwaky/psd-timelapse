/**
 * Unit tests for GallerySurface: renders featured/recent from props,
 * opens video player modal, and invokes action callbacks.
 * AES103 prefix: unit_
 */

import { createElement } from "react";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import {
  GallerySurface,
  type GallerySurfaceProps,
  type GalleryItem,
  type GalleryFeatured,
} from "../src/surface_gallery_component";

const noop = () => {};

function makeFeatured(overrides: Partial<GalleryFeatured> = {}): GalleryFeatured {
  return {
    id: "feat-1",
    title: "Test Hoodie",
    duration: "00:22",
    meta: "1080p",
    path: "hoodie.psd",
    badges: ["Featured"],
    chips: ["1920×1080"],
    ...overrides,
  };
}

function makeItem(overrides: Partial<GalleryItem> = {}): GalleryItem {
  return {
    id: "item-1",
    title: "Test Bomber",
    duration: "00:18",
    meta: "1080p",
    ...overrides,
  };
}

function renderGallery(overrides: Partial<GallerySurfaceProps> = {}) {
  const props: GallerySurfaceProps = {
    featured: null,
    recent: [],
    completedCount: 0,
    onPlay: noop,
    onDownload: noop,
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
    const onDownload = vi.fn();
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
    renderGallery({ featured: makeFeatured(), recent, completedCount: 2, onPlay });
    const btn = screen.getByRole("button", { name: "Play Bomber" });
    await userEvent.click(btn);
    expect(onPlay).toHaveBeenCalledWith("r1");
  });

  it("invokes onDownload when download button is clicked on recent card", async () => {
    const onDownload = vi.fn();
    const recent = [makeItem({ id: "r1", title: "Bomber" })];
    renderGallery({ featured: makeFeatured(), recent, completedCount: 2, onDownload });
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

  it("renders placeholder when videoUrl is absent", async () => {
    const recent = [makeItem({ id: "r1", title: "Bomber" })];
    renderGallery({ featured: makeFeatured(), recent, completedCount: 2 });
    const playBtn = screen.getByRole("button", { name: "Play Bomber" });
    await userEvent.click(playBtn);
    const dialog = screen.getByRole("dialog");
    expect(within(dialog).getByText("play_circle")).toBeInTheDocument();
    expect(within(dialog).queryByRole("video")).not.toBeInTheDocument();
  });

  it("renders <video> element when videoUrl is present", async () => {
    const recent = [makeItem({ id: "r1", title: "Bomber", videoUrl: "blob:http://localhost/test" })];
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
    expect(within(dialog).getByText("play_circle")).toBeInTheDocument();
    expect(dialog.querySelector("video")).toBeNull();

    // Simulate lazy videoUrl resolution prop update
    rerender(
      createElement(GallerySurface, {
        featured: makeFeatured(),
        recent: [makeItem({ id: "r1", title: "Bomber", videoUrl: "blob:http://localhost/resolved" })],
        completedCount: 2,
        onPlay: noop,
        onDownload: noop,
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
    renderGallery({ featured: makeFeatured(), recent, completedCount: 2, onClose });
    await userEvent.click(screen.getByRole("button", { name: "Play Bomber" }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Close video player" }));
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
    const onDownload = vi.fn();
    const recent = [makeItem({ id: "r1", title: "Bomber" })];
    renderGallery({ featured: makeFeatured(), recent, completedCount: 2, onDownload });
    await userEvent.click(screen.getByRole("button", { name: "Play Bomber" }));
    const dialog = screen.getByRole("dialog");
    const downloadBtn = within(dialog).getByRole("button", { name: /Download MP4/i });
    await userEvent.click(downloadBtn);
    expect(onDownload).toHaveBeenCalledWith("r1");
  });

  it("closes modal via Close button", async () => {
    const recent = [makeItem({ id: "r1", title: "Bomber" })];
    renderGallery({ featured: makeFeatured(), recent, completedCount: 2 });
    await userEvent.click(screen.getByRole("button", { name: "Play Bomber" }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Close video player" }));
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
});
