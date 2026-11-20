/**
 * Unit tests for PsdValidate: file validation (extension + magic bytes)
 * and document validation.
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

describe("PsdValidate", () => {
  const validate = new PsdValidate();

  describe("validatePsdFile", () => {
    it("returns valid=true for a .psd file with correct magic bytes", async () => {
      const result = await validate.validatePsdFile(makeFile("test.psd", MAGIC));
      expect(result.valid).toBe(true);
      expect(result.errors).toEqual([]);
      expect(result.layerCount).toBe(0);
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

    it("includes file info in the summary", async () => {
      const result = await validate.validatePsdFile(makeFile("design.psd", MAGIC));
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
