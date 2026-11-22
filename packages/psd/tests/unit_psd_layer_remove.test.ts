/**
 * Unit tests for PsdLayerRemove: immutable layer removal.
 *
 * AES103 prefix: unit_
 */

import { describe, expect, it } from "vitest";
import { PsdLayerRemove } from "../src/capabilities_psd_layer_remove.js";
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

describe("PsdLayerRemove", () => {
  const remove = new PsdLayerRemove();

  it("removes an existing layer and decrements layerCount immutably", () => {
    const input = doc(["A", "B", "C"]);
    const result = remove.removeLayer(input, layerId("layer-1"));

    expect(result.layers.map((l) => l.name)).toEqual(["A", "C"]);
    expect(result.layerCount).toBe(2);
    // original unchanged
    expect(input.layers.map((l) => l.name)).toEqual(["A", "B", "C"]);
    expect(input.layerCount).toBe(3);
  });

  it("returns the document unchanged for an unknown layerId", () => {
    const input = doc(["A", "B"]);
    const result = remove.removeLayer(input, layerId("layer-missing"));
    expect(result.layers.map((l) => l.name)).toEqual(["A", "B"]);
    expect(result.layerCount).toBe(2);
  });

  it("removing the only layer yields layerCount 0", () => {
    const input = doc(["Only"]);
    const result = remove.removeLayer(input, layerId("layer-0"));
    expect(result.layers).toEqual([]);
    expect(result.layerCount).toBe(0);
  });

  it("removes the first and last layer correctly", () => {
    const input = doc(["First", "Middle", "Last"]);
    const first = remove.removeLayer(input, layerId("layer-0"));
    expect(first.layers.map((l) => l.name)).toEqual(["Middle", "Last"]);
    const last = remove.removeLayer(input, layerId("layer-2"));
    expect(last.layers.map((l) => l.name)).toEqual(["First", "Middle"]);
  });
});
