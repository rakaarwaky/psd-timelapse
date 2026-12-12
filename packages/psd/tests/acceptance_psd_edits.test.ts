import { describe, expect, it } from "vitest";
import { createPsdAggregate } from "../src/root_psd_container.js";

describe("acceptance: PSD edits preserve immutability", () => {
  const doc = {
    width: 100,
    height: 100,
    layerCount: 3,
    layers: [
      {
        id: "layer-0",
        name: "Layer 1",
        visible: true,
        bounds: { x: 0, y: 0, width: 100, height: 100 },
      },
      {
        id: "layer-1",
        name: "Layer 2",
        visible: true,
        bounds: { x: 0, y: 0, width: 100, height: 100 },
      },
      {
        id: "layer-2",
        name: "Layer 3",
        visible: true,
        bounds: { x: 0, y: 0, width: 100, height: 100 },
      },
    ],
  } as const;

  it("rearrange_layers returns a new document and leaves the original unchanged", async () => {
    const aggregate = createPsdAggregate();
    const before = JSON.parse(JSON.stringify(doc));
    const out = await aggregate.execute({
      operation: "rearrange_layers",
      document: doc,
      fromIndex: 0,
      toIndex: 2,
    });
    expect(doc).toEqual(before);
    expect(out.document?.layers[0].name).toBe("Layer 2");
    expect(out.document?.layers[2].name).toBe("Layer 1");
  });

  it("remove_layer decrements layerCount and returns unchanged original", async () => {
    const aggregate = createPsdAggregate();
    const out = await aggregate.execute({
      operation: "remove_layer",
      document: doc,
      layerId: "layer-0",
    });
    expect(out.document?.layerCount).toBe(2);
    expect(out.document?.layers.length).toBe(2);
    expect(out.document?.layers[0].id).toBe("layer-1");
    expect(doc.layerCount).toBe(3);
  });
});
