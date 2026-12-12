/**
 * Unit tests for the QueueContainer lifecycle logic in root_web_main_entry.
 *
 * Exercises the exported helpers that back the container's smart behavior:
 *  - localStorage-backed load/save of the active run and completed list
 *  - completedItemFromStorage / serializeCompletedItem round-trip mapping
 *  - mergeCompletedRuns server-truth merge (server wins on duplicates)
 *  - triggerDownload object-URL + anchor click mechanics
 *
 * AES103 prefix: unit_
 */

import {
  afterEach,
  beforeEach,
  describe,
  expect,
  it,
  vi,
  type MockInstance,
} from "vitest";

import {
  loadActiveRun,
  persistActiveRun,
  clearActiveRun,
  loadCompletedRuns,
  loadQueuedRuns,
  persistQueuedRuns,
  clearQueuedRuns,
} from "../../root_run_container";
import {
  saveCompletedRuns,
  completedItemFromStorage,
  serializeCompletedItem,
  mergeCompletedRuns,
  triggerDownload,
} from "../../root_web_queue_container";
import type { CompletedItem } from "../../queue/src/surface_queue_component";

function makeCompleted(overrides: Partial<CompletedItem> = {}): CompletedItem {
  return {
    id: "c1",
    inputPath: "/data/input/ok.psd",
    durationSeconds: 60,
    outputPath: "/o/ok.mp4",
    sizeBytes: 1024,
    ...overrides,
  };
}

describe("QueueContainer — active-run storage", () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it("round-trips the active run id through localStorage", () => {
    persistActiveRun("run-1", "/data/input/ok.psd");
    expect(loadActiveRun()?.runId).toBe("run-1");
    expect(loadActiveRun()?.inputPath).toBe("/data/input/ok.psd");
  });

  it("clearActiveRun removes the active run id", () => {
    persistActiveRun("run-1", "/data/input/ok.psd");
    clearActiveRun();
    expect(loadActiveRun()).toBeNull();
  });

  it("loadActiveRun returns null when no run is stored", () => {
    expect(loadActiveRun()).toBeNull();
  });
});

describe("QueueContainer — completed-run persistence", () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it("round-trips completed runs through save/load", () => {
    saveCompletedRuns([makeCompleted()]);
    const loaded = loadCompletedRuns();
    expect(loaded).toHaveLength(1);
    expect(loaded[0]).toEqual({
      id: "c1",
      outputPath: "/o/ok.mp4",
      sizeBytes: 1024,
      durationSeconds: 60,
    });
  });

  it("loadCompletedRuns returns [] for corrupt JSON", () => {
    localStorage.setItem("pt-completed-runs", "{not valid json");
    expect(loadCompletedRuns()).toEqual([]);
  });

  it("loadCompletedRuns returns [] when nothing is stored", () => {
    expect(loadCompletedRuns()).toEqual([]);
  });
});

describe("QueueContainer — storage record mapping", () => {
  it("completedItemFromStorage maps null outputPath/sizeBytes to undefined", () => {
    const item = completedItemFromStorage({
      id: "c1",
      outputPath: null,
      sizeBytes: null,
    });
    expect(item.outputPath).toBeUndefined();
    expect(item.sizeBytes).toBeUndefined();
    expect(item.durationSeconds).toBe(0);
  });

  it("completedItemFromStorage preserves provided fields", () => {
    const item = completedItemFromStorage({
      id: "c1",
      outputPath: "/o/a.mp4",
      sizeBytes: 42,
      durationSeconds: 12,
    });
    expect(item).toEqual({
      id: "c1",
      inputPath: "",
      outputPath: "/o/a.mp4",
      sizeBytes: 42,
      durationSeconds: 12,
      imageSrc: undefined,
    });
  });

  it("serializeCompletedItem maps undefined fields to null", () => {
    const rec = serializeCompletedItem(
      makeCompleted({ outputPath: undefined, sizeBytes: undefined }),
    );
    expect(rec).toEqual({
      id: "c1",
      outputPath: null,
      sizeBytes: null,
      durationSeconds: 60,
    });
  });

  it("completedItemFromStorage and serializeCompletedItem round-trip", () => {
    const original = makeCompleted();
    const restored = completedItemFromStorage(serializeCompletedItem(original));
    expect(restored.id).toBe(original.id);
    expect(restored.durationSeconds).toBe(original.durationSeconds);
    expect(restored.sizeBytes).toBe(original.sizeBytes);
    expect(restored.outputPath).toBe(original.outputPath);
  });
});

describe("QueueContainer — mergeCompletedRuns (server truth)", () => {
  it("appends server items not present locally", () => {
    const prev = [makeCompleted({ id: "local-1" })];
    const server = [
      makeCompleted({ id: "server-1", inputPath: "/data/input/s.psd" }),
    ];
    const merged = mergeCompletedRuns(prev, server);
    expect(merged).toHaveLength(2);
    expect(merged.map((c) => c.id)).toEqual(["local-1", "server-1"]);
  });

  it("server data wins for duplicate ids", () => {
    const prev = [
      makeCompleted({
        id: "dup",
        durationSeconds: 0,
        inputPath: "/data/input/old.psd",
      }),
    ];
    const server = [
      makeCompleted({
        id: "dup",
        durationSeconds: 99,
        inputPath: "/data/input/new.psd",
      }),
    ];
    const merged = mergeCompletedRuns(prev, server);
    expect(merged).toHaveLength(1);
    expect(merged[0]!.durationSeconds).toBe(99);
    expect(merged[0]!.inputPath).toBe("/data/input/new.psd");
  });

  it("does not mutate the previous array", () => {
    const prev = [makeCompleted({ id: "local-1" })];
    const server = [makeCompleted({ id: "server-1" })];
    mergeCompletedRuns(prev, server);
    expect(prev).toHaveLength(1);
  });
});

describe("QueueContainer — triggerDownload", () => {
  const createObjectURL = vi.fn(
    (_obj: Blob | MediaSource): string => "blob:mock",
  );
  const revokeObjectURL = vi.fn((_url: string): void => {});
  let clickSpy: MockInstance<() => void>;

  beforeEach(() => {
    createObjectURL.mockClear();
    revokeObjectURL.mockClear();
    vi.stubGlobal("URL", {
      createObjectURL,
      revokeObjectURL,
    });
    clickSpy = vi
      .spyOn(HTMLAnchorElement.prototype, "click")
      .mockImplementation(() => {});
  });

  afterEach(() => {
    clickSpy.mockRestore();
    vi.unstubAllGlobals();
  });

  it("creates an object URL, clicks the anchor, and revokes it", () => {
    const blob = new Blob(["data"], { type: "video/mp4" });
    triggerDownload(blob, "out.mp4");

    expect(createObjectURL).toHaveBeenCalledWith(blob);
    expect(clickSpy).toHaveBeenCalledTimes(1);
    expect(revokeObjectURL).toHaveBeenCalledWith("blob:mock");
  });

  it("does not leave the anchor attached to the document", () => {
    const blob = new Blob(["data"]);
    triggerDownload(blob, "out.mp4");
    expect(document.querySelectorAll("a[href='blob:mock']")).toHaveLength(0);
  });
});

describe("QueueContainer — loadCompletedRuns error resilience", () => {
  it("returns [] when localStorage throws on read", () => {
    const spy = vi
      .spyOn(Storage.prototype, "getItem")
      .mockImplementation(() => {
        throw new Error("storage blocked");
      });
    expect(loadCompletedRuns()).toEqual([]);
    spy.mockRestore();
  });
});
// ---------------------------------------------------------------------------
// Queued-run persistence (merged plan Item 2, PR 5)
// ---------------------------------------------------------------------------

describe("QueueContainer — queued-run storage", () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it("round-trips queued records through persist/load", () => {
    persistQueuedRuns([
      { id: "q1", inputPath: "/uploads/a.psd", sizeBytes: 1024 },
      { id: "q2", inputPath: "/uploads/b.psd", sizeBytes: null },
    ]);
    const loaded = loadQueuedRuns();
    expect(loaded).toEqual([
      { id: "q1", inputPath: "/uploads/a.psd", sizeBytes: 1024 },
      { id: "q2", inputPath: "/uploads/b.psd", sizeBytes: null },
    ]);
  });

  it("persists under the pt-queued-runs key", () => {
    persistQueuedRuns([{ id: "q1", inputPath: "/uploads/a.psd" }]);
    expect(JSON.parse(localStorage.getItem("pt-queued-runs")!)).toEqual([
      { id: "q1", inputPath: "/uploads/a.psd" },
    ]);
  });

  it("loadQueuedRuns returns [] when nothing is stored", () => {
    expect(loadQueuedRuns()).toEqual([]);
  });

  it("loadQueuedRuns returns [] for corrupt JSON", () => {
    localStorage.setItem("pt-queued-runs", "{not valid json");
    expect(loadQueuedRuns()).toEqual([]);
  });

  it("clearQueuedRuns removes the persisted list", () => {
    persistQueuedRuns([{ id: "q1", inputPath: "/uploads/a.psd" }]);
    clearQueuedRuns();
    expect(loadQueuedRuns()).toEqual([]);
    expect(localStorage.getItem("pt-queued-runs")).toBeNull();
  });

  it("survives storage unavailability without throwing", () => {
    const getItem = localStorage.getItem;
    localStorage.getItem = () => {
      throw new Error("storage unavailable");
    };
    try {
      expect(loadQueuedRuns()).toEqual([]);
    } finally {
      localStorage.getItem = getItem;
    }
  });
});
