/**
 * Benchmark for PSD parse performance (AES704 coverage).
 *
 * Measures parsePsdFile latency over synthetic PSD Files (1 KB and
 * 10 MB) so a future Web Worker offload decision can be data-driven.
 * These benches report raw latency only; a p95 gate over a 100 MB
 * fixture is not measured here and must be added before relying on a
 * percentile threshold.
 */

import { bench } from "vitest";
import { parsePsdFile } from "../../shared/src/psd/utility_psd_parser.js";

const MAGIC = new Uint8Array([0x38, 0x42, 0x50, 0x53]);

// Structurally valid PSD header + section lengths: layer count lives in
// the Layer and Mask Information section (bytes 38-39), not the reserved
// header bytes 10-11.
const header = new Uint8Array(40);
header.set(MAGIC, 0);
header[5] = 0x01; // version 1 = PSD
header[17] = 0x64; // height = 100
header[21] = 0xc8; // width = 200
header[37] = 0x02; // layer and mask info length = 2
header[39] = 3; // layer count = 3

function makeFile(sizeBytes: number): File {
  const bytes = new Uint8Array(sizeBytes);
  bytes.set(header, 0);
  return new File([bytes], "bench.psd", { type: "image/vnd.adobe.photoshop" });
}

bench("parsePsdFile small PSD", async () => {
  await parsePsdFile(makeFile(1_000));
});

bench("parsePsdFile large PSD", async () => {
  await parsePsdFile(makeFile(10_000_000));
});
