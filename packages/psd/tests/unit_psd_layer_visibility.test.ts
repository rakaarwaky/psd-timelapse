/**
 * Unit tests for PsdLayerVisibility: immutable layer hide/show toggle.
 *
 * AES103 prefix: unit_
 */

import { describe, expect, it } from "vitest";
import { PsdLayerVisibility } from "../src/capabilities_psd_layer_visibility.js";
import type { LayerIdVO } from "../../shared/src/psd/taxonomy_psd_vo.js";

function layerId(id: string): LayerIdVO {
  return { value: id };
}

function doc(names: string[]) {
  return {
    width: 1920,
    height: 1080,
    layerCount: names.length,
    layers: names.map((name, i) => ({
      id: `layer-${i}`,
      name,
      visible: true,
      bounds: { x: 0, y: 0, width: 100, height: 100 },
    })),
  } as const;
}

describe("PsdLayerVisibility", () => {
  const visibility = new PsdLayerVisibility();

  it("toggles an existing layer's visibility immutably", () => {
    const input = doc(["A", "B", "C"]);
    const result = visibility.toggleVisibility(
      input,
      layerId("layer-1"),
      false,
    );

    expect(result.layers[1].visible).toBe(false);
    expect(result.layers[0].visible).toBe(true);
    expect(result.layers[2].visible).toBe(true);
    // original unchanged
    expect(input.layers[1].visible).toBe(true);
  });

  it("leaves visibility unchanged when already set", () => {
    const input = doc(["A", "B"]);
    const result = visibility.toggleVisibility(input, layerId("layer-0"), true);
    expect(result.layers[0].visible).toBe(true);
  });

  it("returns the document unchanged for an unknown layerId", () => {
    const input = doc(["A", "B"]);
    const result = visibility.toggleVisibility(
      input,
      layerId("layer-missing"),
      false,
    );
    expect(result.layers.map((l) => l.visible)).toEqual([true, true]);
  });

  it("handles a single-layer document", () => {
    const input = doc(["Only"]);
    const result = visibility.toggleVisibility(
      input,
      layerId("layer-0"),
      false,
    );
    expect(result.layers[0].visible).toBe(false);
    expect(result.layerCount).toBe(1);
  });

  it("recomputes layerCount to match layers after the edit", () => {
    // a document whose layerCount already diverges from layers.length
    const input = {
      width: 1920,
      height: 1080,
      layerCount: 99,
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
      ],
    } as const;
    const result = visibility.toggleVisibility(
      input,
      layerId("layer-0"),
      false,
    );
    expect(result.layerCount).toBe(2);
  });
});
