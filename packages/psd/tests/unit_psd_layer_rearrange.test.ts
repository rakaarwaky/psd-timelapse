/**
 * Unit tests for PsdLayerRearrange: immutable layer reorder / sort.
 *
 * AES103 prefix: unit_
 */

import { describe, expect, it } from "vitest";
import { PsdLayerRearrange } from "../src/capabilities_psd_layer_rearrange.js";
import type { LayerIndexVO } from "../../shared/src/psd/taxonomy_psd_vo.js";

function layerIndex(value: number): LayerIndexVO {
  return { value };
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

describe("PsdLayerRearrange", () => {
  const rearrange = new PsdLayerRearrange();

  it("moves a layer from one index to another immutably", () => {
    const input = doc(["A", "B", "C", "D"]);
    const result = rearrange.rearrangeLayers(
      input,
      layerIndex(0),
      layerIndex(2),
    );

    expect(result.layers.map((l) => l.name)).toEqual(["B", "C", "A", "D"]);
    expect(result.layerCount).toBe(4);
    // original unchanged
    expect(input.layers.map((l) => l.name)).toEqual(["A", "B", "C", "D"]);
  });

  it("clamps out-of-range fromIndex to the last index", () => {
    const input = doc(["A", "B", "C"]);
    const result = rearrange.rearrangeLayers(
      input,
      layerIndex(99),
      layerIndex(0),
    );
    expect(result.layers.map((l) => l.name)).toEqual(["C", "A", "B"]);
  });

  it("clamps out-of-range toIndex to the last index", () => {
    const input = doc(["A", "B", "C"]);
    const result = rearrange.rearrangeLayers(
      input,
      layerIndex(0),
      layerIndex(99),
    );
    expect(result.layers.map((l) => l.name)).toEqual(["B", "C", "A"]);
  });

  it("returns the document unchanged when fromIndex equals toIndex", () => {
    const input = doc(["A", "B", "C"]);
    const result = rearrange.rearrangeLayers(
      input,
      layerIndex(1),
      layerIndex(1),
    );
    expect(result.layers.map((l) => l.name)).toEqual(["A", "B", "C"]);
  });

  it("clamps a negative fromIndex to 0", () => {
    const input = doc(["A", "B", "C"]);
    const result = rearrange.rearrangeLayers(
      input,
      layerIndex(-5),
      layerIndex(2),
    );
    expect(result.layers.map((l) => l.name)).toEqual(["B", "C", "A"]);
  });

  it("clamps a negative toIndex to 0", () => {
    const input = doc(["A", "B", "C"]);
    const result = rearrange.rearrangeLayers(
      input,
      layerIndex(2),
      layerIndex(-5),
    );
    expect(result.layers.map((l) => l.name)).toEqual(["C", "A", "B"]);
  });

  it("truncates fractional indices toward zero", () => {
    const input = doc(["A", "B", "C"]);
    const result = rearrange.rearrangeLayers(
      input,
      layerIndex(0.9),
      layerIndex(2.9),
    );
    // trunc → from 0, to 2
    expect(result.layers.map((l) => l.name)).toEqual(["B", "C", "A"]);
  });

  it("returns the document unchanged when indices are equal only after clamping", () => {
    const input = doc(["A", "B", "C"]);
    // from -5 clamps to 0, to 0 stays 0 → equal after clamp
    const result = rearrange.rearrangeLayers(
      input,
      layerIndex(-5),
      layerIndex(0),
    );
    expect(result.layers.map((l) => l.name)).toEqual(["A", "B", "C"]);
  });

  it("returns the document unchanged for an empty layer list", () => {
    const input = doc([]);
    const result = rearrange.rearrangeLayers(
      input,
      layerIndex(0),
      layerIndex(0),
    );
    expect(result.layerCount).toBe(0);
    expect(result.layers).toEqual([]);
  });
});
