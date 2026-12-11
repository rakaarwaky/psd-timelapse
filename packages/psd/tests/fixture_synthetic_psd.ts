/**
 * Shared test helper: build a structurally valid minimal PSD with real
 * layer records so parsePsdFile / parsePsdLayers can decode names.
 *
 * The binary layout mirrors the PSD spec:
 *   26-byte fixed header (8BPS, version 1, channels, H/W, depth, mode)
 *   color mode data length (uint32 = 0)
 *   image resources length (uint32 = 0)
 *   layer & mask info length (uint32)
 *     4-byte layer info length
 *     2-byte signed int16 layer count
 *     N layer records (rect, channels, blend, opacity, flags, extra)
 *
 * Each layer record carries a Pascal name inside its extra-data block so
 * readLayerName() resolves it without a luni tag.
 */

export interface SyntheticLayer {
  readonly name: string;
  readonly visible?: boolean;
  readonly bounds?: {
    readonly left: number;
    readonly top: number;
    readonly right: number;
    readonly bottom: number;
  };
}

function u32(value: number): number[] {
  return [
    (value >>> 24) & 0xff,
    (value >>> 16) & 0xff,
    (value >>> 8) & 0xff,
    value & 0xff,
  ];
}

function u16(value: number): number[] {
  return [(value >>> 8) & 0xff, value & 0xff];
}

/** Encode a layer record: rect + channels + blend + opacity/clip/flags + extra. */
function encodeLayerRecord(layer: SyntheticLayer): number[] {
  const b = layer.bounds ?? { left: 0, top: 0, right: 100, bottom: 100 };
  const out: number[] = [];
  // Rectangle: top, left, bottom, right (int32 big-endian).
  out.push(...u32(b.top), ...u32(b.left), ...u32(b.bottom), ...u32(b.right));
  // Channel count (int16) = 0 (no channel data needed for name parsing).
  out.push(...u16(0));
  // Signature "8BIM" + blend key "norm".
  out.push(0x38, 0x42, 0x49, 0x4d, 0x6e, 0x6f, 0x72, 0x6d);
  // Opacity 255, clipping 0, flags (bit0 = hidden), filler 0.
  const flags = layer.visible === false ? 0x01 : 0x00;
  out.push(255, 0, flags, 0);
  // Extra-data block: mask length (0) + blending ranges length (0) +
  // Pascal name (len + chars, padded to 4).
  const nameBytes = Array.from(layer.name, (ch) => ch.charCodeAt(0) & 0xff);
  const extra: number[] = [];
  extra.push(...u32(0)); // mask data length 0
  extra.push(...u32(0)); // blending ranges length 0
  extra.push(nameBytes.length);
  extra.push(...nameBytes);
  while (extra.length % 4 !== 0) extra.push(0);
  out.push(...u32(extra.length));
  out.push(...extra);
  return out;
}

/** Build a Uint8Array for a PSD with the given layers. */
export function buildSyntheticPsd(
  layers: readonly SyntheticLayer[],
  width = 200,
  height = 100,
): Uint8Array {
  const records: number[] = [];
  for (const layer of layers) records.push(...encodeLayerRecord(layer));

  // Section content per PSD spec:
  //   [4-byte inner layer-info length] [2-byte signed int16 count] [N layer records]
  const innerLength = 2 + records.length; // inner length field + count + records
  const bytes: number[] = [];
  // Fixed header (26 bytes).
  bytes.push(0x38, 0x42, 0x50, 0x53); // 8BPS
  bytes.push(0x00, 0x01); // version 1
  bytes.push(0x00, 0x00, 0x00, 0x00, 0x00, 0x00); // reserved
  bytes.push(...u16(1)); // channels
  bytes.push(...u32(height));
  bytes.push(...u32(width));
  bytes.push(...u16(8)); // depth
  bytes.push(...u16(0)); // color mode
  // Color mode data length 0.
  bytes.push(...u32(0));
  // Image resources length 0.
  bytes.push(...u32(0));
  // Layer & mask info length (4-byte big-endian uint32 = inner section size).
  bytes.push(...u32(innerLength));
  // Inner layer-info length (4 bytes) then layer count (signed int16).
  bytes.push(...u32(innerLength));
  const count = layers.length;
  bytes.push(...u16(count > 0x7fff ? count - 0x10000 : count));
  // Layer records.
  bytes.push(...records);
  return new Uint8Array(bytes);
}

/** Wrap bytes in a File whose arrayBuffer() returns them (jsdom-safe). */
export function syntheticPsdFile(
  name: string,
  layers: readonly SyntheticLayer[],
  width = 200,
  height = 100,
): File {
  const bytes = buildSyntheticPsd(layers, width, height);
  const file = new File([bytes as unknown as BlobPart], name, {
    type: "application/octet-stream",
  });
  if (
    typeof (file as unknown as { arrayBuffer?: unknown }).arrayBuffer !==
    "function"
  ) {
    Object.defineProperty(file, "arrayBuffer", {
      value: () => Promise.resolve(bytes.slice().buffer),
      configurable: true,
    });
  }
  return file;
}
