/**
 * Unit tests for parsing real PSD fixtures and Pascal-name null stripping.
 *
 * - Parses the repository fixtures `sycan-front-shirt.psd` (4 real layers)
 *   and `sycan-pants.psd` (2 real layers) to prove the Layer and Mask
 *   Information offsets decode production files, not only synthetic ones.
 * - Exercises `parsePsdLayers` against a record whose Pascal name carries a
 *   trailing null terminator inside its declared length, proving
 *   `decodeLatin1` strips it.
 *
 * AES103 prefix: unit_
 */

import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import {
  parsePsdFile,
  parsePsdLayers,
  parsePsdLayerCount,
} from "../../shared/src/psd/utility_psd_parser";
import { buildSyntheticPsd } from "./fixture_synthetic_psd.js";

function fileFrom(name: string, bytes: Uint8Array): File {
  const file = new File([bytes as unknown as BlobPart], name, {
    type: "image/vnd.adobe.photoshop",
  });
  Object.defineProperty(file, "arrayBuffer", {
    value: async () => Promise.resolve(bytes.slice()),
    configurable: true,
  });
  return file;
}

function readFixture(name: string): Uint8Array {
  return new Uint8Array(readFileSync(`../fixtures/${name}`));
}

describe("parse real PSD fixtures", () => {
  it("decodes 4 real layers from sycan-front-shirt.psd", async () => {
    const bytes = readFixture("sycan-front-shirt.psd");
    const doc = await parsePsdFile(fileFrom("sycan-front-shirt.psd", bytes));
    expect(doc.layerCount).toBe(4);
    expect(doc.layers).toHaveLength(4);
    expect(doc.layers.map((layer) => layer.name)).toEqual([
      "mockup only hoodie",
      "design left",
      "design right",
      "design center",
    ]);
    expect(doc.width).toBeGreaterThan(0);
    expect(doc.height).toBeGreaterThan(0);
  });

  it("decodes 2 real layers from sycan-pants.psd", async () => {
    const bytes = readFixture("sycan-pants.psd");
    const doc = await parsePsdFile(fileFrom("sycan-pants.psd", bytes));
    expect(doc.layerCount).toBe(2);
    expect(doc.layers).toHaveLength(2);
    // The pants fixture stores its name with a trailing null; decodeLatin1
    // strips it so the panel shows the clean name.
    expect(doc.layers.map((layer) => layer.name)).toContain("pants-composite");
  });

  it("parsePsdLayerCount reads the real count from the fixtures", () => {
    // The raw signed-int16 count includes section dividers; parsePsdLayers
    // drops the unnamed ones, so the front-shirt file yields 4 real layers
    // and the pants file yields 2 real layers from a raw count of 3.
    expect(
      parsePsdLayerCount(readFixture("sycan-front-shirt.psd"), "front"),
    ).toBe(4);
    expect(parsePsdLayerCount(readFixture("sycan-pants.psd"), "pants")).toBe(3);
  });
});

describe("Pascal layer name null-terminator stripping", () => {
  it("strips a trailing null terminator from a Pascal layer name", () => {
    // Build one layer record whose Pascal name is "shirt\0" (length 6,
    // including the trailing null). decodeLatin1 must drop the null so the
    // panel shows "shirt", not "shirt\0".
    const bytes = buildSyntheticPsd([{ name: "shirt\0" }], 100, 50);
    const count = parsePsdLayerCount(bytes, "null-term");
    const layers = parsePsdLayers(bytes, "null-term", count);
    expect(layers).toHaveLength(1);
    expect(layers[0]?.name).toBe("shirt");
  });
});

describe("UTF-16BE (luni) layer name null-terminator stripping (G3)", () => {
  it("strips a trailing null terminator from a luni UTF-16BE name", async () => {
    // The sycan-pants.psd fixture stores its real layer names in `luni`
    // (Unicode) tags, each with a trailing null terminator in the UTF-16BE
    // payload: charCount includes the null, so the raw decode yields
    // "pants-composite\0". decodeUtf16BE must strip it so the panel shows
    // the clean name. This is the dedicated UTF-16 counterpart to the
    // Pascal-name test above.
    const bytes = readFixture("sycan-pants.psd");
    const doc = await parsePsdFile(fileFrom("sycan-pants.psd", bytes));
    const names = doc.layers.map((layer) => layer.name);
    expect(names).toContain("pants-composite");
    expect(names).toContain("pants");
    // The stripped names must carry no trailing null character.
    for (const name of names) {
      expect(name.endsWith("\0")).toBe(false);
    }
  });
});
