/**
 * Dogfood test for the psd feature: exercise a real edit session through
 * the aggregate facade (validate → rearrange → toggle → remove).
 *
 * AES103 prefix: dogfood_
 */

import { describe, expect, it } from "vitest";
import { createPsdAggregate } from "../src/root_psd_container.js";
import type { PsdDocumentVO } from "../../shared/src/psd/taxonomy_psd_vo.js";

describe("PSD dogfood edit", () => {
  it("runs a validate → rearrange → toggle → remove edit session", async () => {
    const aggregate = createPsdAggregate();
    const doc: PsdDocumentVO = {
      width: 1920,
      height: 1080,
      layerCount: 3,
      layers: [
        {
          id: "layer-0",
          name: "A",
          visible: true,
          bounds: { x: 0, y: 0, width: 100, height: 100 },
        },
        {
          id: "layer-1",
          name: "B",
          visible: true,
          bounds: { x: 0, y: 0, width: 100, height: 100 },
        },
        {
          id: "layer-2",
          name: "C",
          visible: true,
          bounds: { x: 0, y: 0, width: 100, height: 100 },
        },
      ],
    };

    const rearranged = await aggregate.execute({
      operation: "rearrange_layers",
      document: doc,
      fromIndex: 0,
      toIndex: 2,
    });
    expect(rearranged.document?.layers.map((l) => l.name)).toEqual([
      "B",
      "C",
      "A",
    ]);

    const hidden = await aggregate.execute({
      operation: "toggle_visibility",
      document: rearranged.document!,
      layerId: "layer-1",
      visible: false,
    });
    expect(
      hidden.document?.layers.find((l) => l.id === "layer-1")?.visible,
    ).toBe(false);

    const removed = await aggregate.execute({
      operation: "remove_layer",
      document: hidden.document!,
      layerId: "layer-2",
    });
    expect(removed.editResult?.ok).toBe(true);
    expect(removed.document?.layerCount).toBe(2);
    expect(removed.document?.layers.map((l) => l.name)).toEqual(["B", "A"]);
  });
});
