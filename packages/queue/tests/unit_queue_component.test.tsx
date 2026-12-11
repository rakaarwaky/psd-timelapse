/**
 * Unit tests for QueueSurface: renders active/queued/completed sections from props.
 * AES103 prefix: unit_
 */

import { act, fireEvent, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import type { CompletedItem, QueuedItem } from "../src/surface_queue_component";
import {
  makeRun,
  makeProgress,
  makeCompletedItem,
  makeQueuedItem,
  renderQueue,
} from "./unit_queue_test_helpers";

describe("QueueSurface — banner heads", () => {
  it("renders banner <h2> headings Queued, Active, Completed", () => {
    renderQueue();
    const headings = screen.getAllByRole("heading", { level: 2 });
    expect(headings.map((h) => h.textContent)).toEqual([
      "Queued",
      "Active",
      "Completed",
    ]);
    expect(headings).toHaveLength(3);
    expect(
      headings.every((h) => h.classList.contains("pt-queue-banner-title")),
    ).toBe(true);
  });
});

describe("QueueSurface — active section", () => {
  it("renders idle placeholder when no active run", () => {
    renderQueue();
    const section = screen.getByRole("region", { name: "Active processing" });
    expect(section).toHaveTextContent("No active render");
  });

  it("renders active run with processing chip and filename", () => {
    renderQueue({ active: { run: makeRun(), progress: null } });
    const section = screen.getByRole("region", { name: "Active processing" });
    expect(section).toHaveTextContent("PROCESSING");
    expect(section).toHaveTextContent("art.psd");
  });

  it("renders progress bar with ARIA attributes from snapshot", () => {
    renderQueue({ active: { run: makeRun(), progress: makeProgress() } });
    const bar = screen.getByRole("progressbar", { name: "Render progress" });
    expect(bar).toHaveAttribute("aria-valuenow", "42");
    expect(bar).toHaveAttribute("aria-valuemin", "0");
    expect(bar).toHaveAttribute("aria-valuemax", "100");
    expect(bar).toHaveAttribute("aria-valuetext", "42%: compositing layer 42");
  });

  it("renders frame telemetry from progress snapshot", () => {
    renderQueue({ active: { run: makeRun(), progress: makeProgress() } });
    const section = screen.getByRole("region", { name: "Active processing" });
    expect(section).toHaveTextContent("Frame 42 / 100");
    expect(section).toHaveTextContent("compositing layer 42");
  });

  it("clamps progress percent to 0–100", () => {
    renderQueue({
      active: { run: makeRun(), progress: makeProgress({ percent: 150 }) },
    });
    const bar = screen.getByRole("progressbar", { name: "Render progress" });
    expect(bar).toHaveAttribute("aria-valuenow", "100");
  });

  it("renders progress percent 0 at the lower boundary", () => {
    renderQueue({
      active: { run: makeRun(), progress: makeProgress({ percent: 0 }) },
    });
    const bar = screen.getByRole("progressbar", { name: "Render progress" });
    expect(bar).toHaveAttribute("aria-valuenow", "0");
  });

  it("clamps negative progress percent to 0", () => {
    renderQueue({
      active: { run: makeRun(), progress: makeProgress({ percent: -5 }) },
    });
    const bar = screen.getByRole("progressbar", { name: "Render progress" });
    expect(bar).toHaveAttribute("aria-valuenow", "0");
  });

  it("renders progress percent 100 at the upper boundary", () => {
    renderQueue({
      active: { run: makeRun(), progress: makeProgress({ percent: 100 }) },
    });
    const bar = screen.getByRole("progressbar", { name: "Render progress" });
    expect(bar).toHaveAttribute("aria-valuenow", "100");
  });
});

describe("QueueSurface — queued section", () => {
  it("renders empty placeholder when no queued items", () => {
    renderQueue();
    const section = screen.getByRole("region", { name: "Queued renders" });
    expect(section).toHaveTextContent("No queued renders");
  });

  it("renders queued items with position and filename", () => {
    const queued: QueuedItem[] = [
      { id: "q1", inputPath: "/data/input/first.psd", position: 1 },
      {
        id: "q2",
        inputPath: "/data/input/second.psd",
        position: 2,
        sizeBytes: 5242880,
      },
    ];
    renderQueue({ queued });
    const section = screen.getByRole("region", { name: "Queued renders" });
    expect(section).toHaveTextContent("01");
    expect(section).toHaveTextContent("first.psd");
    expect(section).toHaveTextContent("02");
    expect(section).toHaveTextContent("second.psd");
    expect(section).toHaveTextContent("5.0 MiB");
  });
});

describe("QueueSurface — completed section", () => {
  it("renders empty placeholder when no completed items", () => {
    renderQueue();
    const section = screen.getByRole("region", { name: "Completed renders" });
    expect(section).toHaveTextContent("No completed renders");
  });

  it("renders completed items with filename and duration", () => {
    const completed: CompletedItem[] = [
      makeCompletedItem({
        inputPath: "/data/input/done.psd",
        durationSeconds: 125,
        sizeBytes: 10485760,
      }),
    ];
    renderQueue({ completed });
    const section = screen.getByRole("region", { name: "Completed renders" });
    expect(section).toHaveTextContent("done.psd");
    expect(section).toHaveTextContent("2:05");
    expect(section).toHaveTextContent("10.0 MiB");
  });

  it("renders imageSrc artwork when provided", () => {
    const completed: CompletedItem[] = [
      makeCompletedItem({
        inputPath: "/data/input/ok.psd",
        imageSrc: "https://example.com/thumb.png",
      }),
    ];
    renderQueue({ completed });
    const section = screen.getByRole("region", { name: "Completed renders" });
    const img = within(section).getByRole("img", { name: /ok\.psd/i });
    expect(img).toHaveAttribute("src", "https://example.com/thumb.png");
  });

  it("renders monogram tile when imageSrc is absent", () => {
    const completed: CompletedItem[] = [
      makeCompletedItem({
        inputPath: "/data/input/ok.psd",
        imageSrc: undefined,
      }),
    ];
    renderQueue({ completed });
    const section = screen.getByRole("region", { name: "Completed renders" });
    expect(within(section).queryByRole("img")).not.toBeInTheDocument();
  });

  it("formats a zero duration as 0:00", () => {
    const completed: CompletedItem[] = [
      makeCompletedItem({
        inputPath: "/data/input/zero.psd",
        durationSeconds: 0,
      }),
    ];
    renderQueue({ completed });
    const section = screen.getByRole("region", { name: "Completed renders" });
    expect(section).toHaveTextContent("0:00");
  });

  it("formats a sub-minute duration with zero-padded seconds", () => {
    const completed: CompletedItem[] = [
      makeCompletedItem({
        inputPath: "/data/input/quick.psd",
        durationSeconds: 7,
      }),
    ];
    renderQueue({ completed });
    const section = screen.getByRole("region", { name: "Completed renders" });
    expect(section).toHaveTextContent("0:07");
  });

  it("formats a zero-byte size as 0 B", () => {
    const completed: CompletedItem[] = [
      makeCompletedItem({ inputPath: "/data/input/empty.psd", sizeBytes: 0 }),
    ];
    renderQueue({ completed });
    const section = screen.getByRole("region", { name: "Completed renders" });
    expect(section).toHaveTextContent("0 B");
  });

  it("disables Download button when outputPath is undefined", () => {
    const completed: CompletedItem[] = [
      makeCompletedItem({
        inputPath: "/data/input/fail.psd",
        durationSeconds: 30,
        outputPath: undefined,
      }),
    ];
    renderQueue({ completed });
    const section = screen.getByRole("region", { name: "Completed renders" });
    const btn = within(section).getByRole("button", {
      name: /Download fail\.psd/i,
    });
    expect(btn).toBeDisabled();
  });

  it("enables Download button when outputPath is provided", () => {
    const completed: CompletedItem[] = [
      makeCompletedItem({
        inputPath: "/data/input/ok.psd",
        outputPath: "/data/out/ok.mp4",
      }),
    ];
    renderQueue({ completed });
    const section = screen.getByRole("region", { name: "Completed renders" });
    const btn = within(section).getByRole("button", {
      name: /Download ok\.psd/i,
    });
    expect(btn).toBeEnabled();
  });

  it("invokes onDownload with itemId when Download is clicked", async () => {
    const onDownload = vi.fn();
    const completed: CompletedItem[] = [makeCompletedItem()];
    renderQueue({ completed, onDownload });
    const section = screen.getByRole("region", { name: "Completed renders" });
    const btn = within(section).getByRole("button", {
      name: /Download ok\.psd/i,
    });
    await userEvent.click(btn);
    expect(onDownload).toHaveBeenCalledWith("c1");
  });

  it("labels the Download button with the item filename", () => {
    const completed: CompletedItem[] = [makeCompletedItem()];
    renderQueue({ completed });
    const section = screen.getByRole("region", { name: "Completed renders" });
    expect(
      within(section).getByRole("button", { name: "Download ok.psd" }),
    ).toBeInTheDocument();
  });

  it("does not invoke onDownload when Download button is disabled", async () => {
    const onDownload = vi.fn();
    const completed: CompletedItem[] = [
      makeCompletedItem({
        inputPath: "/data/input/fail.psd",
        durationSeconds: 30,
        outputPath: undefined,
      }),
    ];
    renderQueue({ completed, onDownload });
    const section = screen.getByRole("region", { name: "Completed renders" });
    const btn = within(section).getByRole("button", {
      name: /Download fail\.psd/i,
    });
    expect(btn).toBeDisabled();
    await userEvent.click(btn);
    expect(onDownload).not.toHaveBeenCalled();
  });
});

describe("QueueSurface — action callbacks", () => {
  it("invokes onPause with runId when Pause is clicked", async () => {
    const onPause = vi.fn();
    renderQueue({
      active: { run: makeRun({ run_id: "r42" }), progress: makeProgress() },
      onPause,
    });
    const btn = screen.getByRole("button", { name: "Pause render" });
    await userEvent.click(btn);
    expect(onPause).toHaveBeenCalledWith("r42");
  });

  it("invokes onCancel with runId when Cancel is clicked", async () => {
    const onCancel = vi.fn();
    renderQueue({
      active: { run: makeRun({ run_id: "r42" }), progress: makeProgress() },
      onCancel,
    });
    const btn = screen.getByRole("button", { name: "Cancel render" });
    await userEvent.click(btn);
    expect(onCancel).toHaveBeenCalledWith("r42");
  });

  it("renders without crashing when execute reports failure", async () => {
    const execute = vi.fn((_req: { operation: string }) => ({
      ok: false,
      state: null,
      error: "boom",
    }));
    const activeRun = makeRun({ run_id: "r42" });
    renderQueue({
      active: { run: activeRun, progress: makeProgress() },
      onCancel: (runId: string) => {
        if (runId === activeRun.run_id) {
          void execute({ operation: "cancel" });
        }
      },
    });
    const btn = screen.getByRole("button", { name: "Cancel render" });
    await userEvent.click(btn);
    expect(execute).toHaveBeenCalledWith({ operation: "cancel" });
    expect(
      screen.getByRole("region", { name: "Active processing" }),
    ).toBeInTheDocument();
  });
});

describe("QueueSurface — ARIA labels", () => {
  it("uses default ARIA labels when none provided", () => {
    renderQueue();
    expect(
      screen.getByRole("region", { name: "Active processing" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("region", { name: "Queued renders" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("region", { name: "Completed renders" }),
    ).toBeInTheDocument();
  });

  it("uses custom ARIA labels when provided", () => {
    renderQueue({
      ariaLabelActive: "Custom active",
      ariaLabelQueued: "Custom queued",
      ariaLabelCompleted: "Custom completed",
    });
    expect(
      screen.getByRole("region", { name: "Custom active" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("region", { name: "Custom queued" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("region", { name: "Custom completed" }),
    ).toBeInTheDocument();
  });
});

describe("QueueSurface — active modifier class", () => {
  it("applies pt-queue-banner-active only to the Active region", () => {
    renderQueue();
    const active = screen.getByRole("region", { name: "Active processing" });
    expect(active.classList.contains("pt-queue-banner-active")).toBe(true);
    expect(active.classList.contains("pt-queue-banner")).toBe(true);

    const queued = screen.getByRole("region", { name: "Queued renders" });
    expect(queued.classList.contains("pt-queue-banner-active")).toBe(false);
    expect(queued.classList.contains("pt-queue-banner")).toBe(true);

    const completed = screen.getByRole("region", { name: "Completed renders" });
    expect(completed.classList.contains("pt-queue-banner-active")).toBe(false);
    expect(completed.classList.contains("pt-queue-banner")).toBe(true);
  });
});

describe("QueueSurface — clear button", () => {
  it("is absent when no completed items exist", () => {
    renderQueue({ completed: [] });
    expect(
      screen.queryByRole("button", { name: /Clear \d+ completed render/ }),
    ).not.toBeInTheDocument();
  });

  it("renders with pt-queue-banner-clear class when completed items exist", () => {
    const completed = [makeCompletedItem()];
    renderQueue({ completed });
    const btn = screen.getByRole("button", {
      name: /Clear \d+ completed render/,
    });
    expect(btn.classList.contains("pt-queue-banner-clear")).toBe(true);
  });

  it("uses singular aria-label for 1 completed item", () => {
    const completed = [makeCompletedItem()];
    renderQueue({ completed });
    const btn = screen.getByRole("button", {
      name: "Clear 1 completed render",
    });
    expect(btn).toBeInTheDocument();
  });

  it("uses plural aria-label for N (>1) completed items", () => {
    const completed = [
      makeCompletedItem(),
      makeCompletedItem({ id: "c2" }),
      makeCompletedItem({ id: "c3" }),
    ];
    renderQueue({ completed });
    const btn = screen.getByRole("button", {
      name: "Clear 3 completed renders",
    });
    expect(btn).toBeInTheDocument();
  });

  it("clicking Clear removes all completed items and shows empty placeholder", async () => {
    const completed = [makeCompletedItem(), makeCompletedItem({ id: "c2" })];
    renderQueue({ completed });
    const section = screen.getByRole("region", { name: "Completed renders" });
    expect(section).toHaveTextContent("ok.psd");

    const btn = screen.getByRole("button", {
      name: /Clear 2 completed renders/,
    });
    await userEvent.click(btn);

    expect(
      screen.getByRole("region", { name: "Completed renders" }),
    ).toHaveTextContent("No completed renders");
    expect(
      screen.queryByRole("button", { name: /Clear \d+ completed render/ }),
    ).not.toBeInTheDocument();
  });
});

describe("QueueSurface — header", () => {
  it("shows active count when a run is active", () => {
    renderQueue({ active: { run: makeRun(), progress: null } });
    expect(screen.getByText("1 Active")).toBeInTheDocument();
  });

  it("shows Idle when no run is active", () => {
    renderQueue();
    expect(screen.getByText("Idle")).toBeInTheDocument();
  });
});

// ---------------------------------------------------------------------------
// Add PSD picker + queued-row remove contract (merged plan Item 2, PR 5)
// ---------------------------------------------------------------------------

describe("QueueSurface — Add PSD control (Item 2 PR 5)", () => {
  it("emits the chosen File through onAddPsd and never navigates", async () => {
    const user = userEvent.setup();
    const onAddPsd = vi.fn();
    renderQueue({ onAddPsd });

    const control = screen.getByTestId("pt-queue-add");
    expect(control.tagName).toBe("BUTTON");
    await user.click(control);

    const file = new File(["psd"], "hoodie.psd", {
      type: "image/vnd.adobe.photoshop",
    });
    const input = screen.getByTestId("pt-queue-add-input") as HTMLInputElement;
    expect(input.accept).toBe(".psd");
    Object.defineProperty(input, "files", { value: [file] });
    fireEvent.change(input);

    expect(onAddPsd).toHaveBeenCalledTimes(1);
    expect(onAddPsd).toHaveBeenCalledWith(file);
  });

  it("does not throw when onAddPsd is absent (optional no-op)", async () => {
    const user = userEvent.setup();
    renderQueue();
    await user.click(screen.getByTestId("pt-queue-add"));
    const input = screen.getByTestId("pt-queue-add-input") as HTMLInputElement;
    Object.defineProperty(input, "files", {
      value: [
        new File(["psd"], "hoodie.psd", { type: "image/vnd.adobe.photoshop" }),
      ],
    });
    expect(() => fireEvent.change(input)).not.toThrow();
  });
});

describe("QueueSurface — queued-row remove contract (Item 2 PR 5)", () => {
  it("calls onRemoveQueued (not onCancel) when removing a queued row", async () => {
    vi.useFakeTimers();
    try {
      const onRemoveQueued = vi.fn();
      const onCancel = vi.fn();
      renderQueue({
        queued: [makeQueuedItem()],
        onRemoveQueued,
        onCancel,
      });

      fireEvent.click(
        screen.getByRole("button", { name: "Cancel queued item pending.psd" }),
      );
      act(() => {
        vi.advanceTimersByTime(300);
      });
      expect(onRemoveQueued).toHaveBeenCalledWith("q1");
      expect(onCancel).not.toHaveBeenCalled();
    } finally {
      vi.useRealTimers();
    }
  });

  it("falls back to onCancel when onRemoveQueued is absent", async () => {
    vi.useFakeTimers();
    try {
      const onCancel = vi.fn();
      renderQueue({
        queued: [makeQueuedItem()],
        onCancel,
      });
      fireEvent.click(
        screen.getByRole("button", { name: "Cancel queued item pending.psd" }),
      );
      act(() => {
        vi.advanceTimersByTime(300);
      });
      expect(onCancel).toHaveBeenCalledWith("q1");
    } finally {
      vi.useRealTimers();
    }
  });
});

describe("QueueSurface — completed-card gallery navigation (Item 3 PR 12)", () => {
  it("invokes onViewInGallery with the completed item id", async () => {
    const onViewInGallery = vi.fn();
    renderQueue({
      completed: [makeCompletedItem()],
      onViewInGallery,
    });
    fireEvent.click(screen.getByTestId("pt-queue-done-view"));
    expect(onViewInGallery).toHaveBeenCalledWith("c1");
  });
});
