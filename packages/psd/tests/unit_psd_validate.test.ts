/**
 * Unit tests for PsdValidate: file validation (extension + magic bytes +
 * Layer and Mask Information section) and document validation.
 *
 * AES103 prefix: unit_
 */

import { describe, expect, it } from "vitest";
import { PsdValidate } from "../src/capabilities_psd_validate.js";
import { PsdValidationError } from "../../shared/src/psd/taxonomy_psd_error.js";

function makeFile(name: string, bytes: Uint8Array): File {
  const file = new File([bytes as unknown as BlobPart], name, {
    type: "image/vnd.adobe.photoshop",
  });
  Object.defineProperty(file, "arrayBuffer", {
    value: async () => Promise.resolve(bytes.slice()),
    configurable: true,
  });
  return file;
}

const MAGIC = new Uint8Array([0x38, 0x42, 0x50, 0x53]); // "8BPS"

/**
 * Build a structurally valid minimal PSD: 26-byte header (8BPS magic,
 * version 1, width/height) + color mode data length (0) + image
 * resources length (0) + layer and mask info length + 2-byte layer count.
 */
function makeMinimalPsd(layerCount: number, width = 100, height = 50): Uint8Array {
  const bytes = new Uint8Array(26 + 4 + 4 + 4 + 2);
  bytes.set(MAGIC, 0);
  bytes[4] = 0x00; // version high
  bytes[5] = 0x01; // version low (1 = PSD)
  // bytes 6-11 reserved (must be 0)
  bytes[12] = 0x00; // channels high
  bytes[13] = 0x04; // channels low
  // height at bytes 14-17 (big-endian uint32)
  bytes[14] = (height >>> 24) & 0xff;
  bytes[15] = (height >>> 16) & 0xff;
  bytes[16] = (height >>> 8) & 0xff;
  bytes[17] = height & 0xff;
  // width at bytes 18-21 (big-endian uint32)
  bytes[18] = (width >>> 24) & 0xff;
  bytes[19] = (width >>> 16) & 0xff;
  bytes[20] = (width >>> 8) & 0xff;
  bytes[21] = width & 0xff;
  bytes[22] = 0x00; // depth high
  bytes[23] = 0x08; // depth low (8)
  bytes[24] = 0x00; // color mode high
  bytes[25] = 0x03; // color mode low (RGB)
  // color mode data length (bytes 26-29) = 0
  // image resources length (bytes 30-33) = 0
  // layer and mask info length (bytes 34-37) = 2
  bytes[34] = 0x00;
  bytes[35] = 0x00;
  bytes[36] = 0x00;
  bytes[37] = 0x02;
  // layer count (bytes 38-39, big-endian uint16)
  bytes[38] = (layerCount >>> 8) & 0xff;
  bytes[39] = layerCount & 0xff;
  return bytes;
}

describe("PsdValidate", () => {
  const validate = new PsdValidate();

  describe("validatePsdFile", () => {
    it("returns valid=true with the real layer count for a structurally valid .psd file", async () => {
      const result = await validate.validatePsdFile(makeFile("test.psd", makeMinimalPsd(3)));
      expect(result.valid).toBe(true);
      expect(result.errors).toEqual([]);
      expect(result.layerCount).toBe(3);
      expect(result.summary).toMatchObject({ width: 100, height: 50 });
    });

    it("throws PsdValidationError INVALID_EXTENSION for a non-.psd file", async () => {
      await expect(validate.validatePsdFile(makeFile("test.png", MAGIC))).rejects.toBeInstanceOf(PsdValidationError);
    });

    it("returns valid=false for a .psd file with bad magic bytes", async () => {
      const result = await validate.validatePsdFile(
        makeFile("test.psd", new Uint8Array([0, 0, 0, 0])),
      );
      expect(result.valid).toBe(false);
      expect(result.errors).toContain("Invalid PSD format: missing 8BPS magic bytes in test.psd");
    });

    it("returns valid=false with EMPTY_LAYER_INFO when the layer and mask info section is zero-length", async () => {
      const bytes = makeMinimalPsd(3);
      // zero the layer and mask info length (bytes 34-37)
      bytes[34] = 0;
      bytes[35] = 0;
      bytes[36] = 0;
      bytes[37] = 0;
      const result = await validate.validatePsdFile(makeFile("empty.psd", bytes));
      expect(result.valid).toBe(false);
      expect(result.errors.join("; ")).toContain("layer and mask info section is missing or empty");
      expect(result.layerCount).toBe(0);
    });

    it("returns valid=false with TRUNCATED_LAYER_INFO when the layer and mask info section extends past EOF", async () => {
      const bytes = makeMinimalPsd(3);
      // claim a huge layer and mask info length (bytes 34-37)
      bytes[34] = 0x00;
      bytes[35] = 0x21;
      bytes[36] = 0xc5;
      bytes[37] = 0x62;
      const result = await validate.validatePsdFile(makeFile("corrupt.psd", bytes));
      expect(result.valid).toBe(false);
      expect(result.errors.join("; ")).toContain("truncated");
      expect(result.layerCount).toBe(0);
    });

    it("returns valid=false when the file is too short to contain the section lengths", async () => {
      // only the 26-byte header, no length fields after it
      const result = await validate.validatePsdFile(
        makeFile("short.psd", makeMinimalPsd(1).slice(0, 26)),
      );
      expect(result.valid).toBe(false);
      expect(result.errors.join("; ")).toContain("truncated");
    });

    it("includes file info in the summary", async () => {
      const result = await validate.validatePsdFile(makeFile("design.psd", makeMinimalPsd(2)));
      expect(result.summary).toHaveProperty("name", "design.psd");
      expect(result.summary).toHaveProperty("sizeBytes");
      expect(result.summary).toHaveProperty("type");
    });
  });

  describe("validatePsdDocument", () => {
    const doc = {
      width: 1920,
      height: 1080,
      layerCount: 2,
      layers: [
        { id: "layer-0", name: "Layer 1", visible: true, bounds: { x: 0, y: 0, width: 100, height: 100 } },
        { id: "layer-1", name: "Layer 2", visible: false, bounds: { x: 0, y: 0, width: 100, height: 100 } },
      ],
    } as const;

    it("returns valid=true for a well-formed document", () => {
      const result = validate.validatePsdDocument(doc);
      expect(result.valid).toBe(true);
      expect(result.errors).toEqual([]);
      expect(result.layerCount).toBe(2);
    });

    it("returns valid=false when layerCount does not match actual layers", () => {
      const bad = { ...doc, layerCount: 5 };
      const result = validate.validatePsdDocument(bad);
      expect(result.valid).toBe(false);
      expect(result.errors).toContain("Declared layerCount 5 != actual layers 2");
    });
  });
});