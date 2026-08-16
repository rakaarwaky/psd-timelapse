# SYCAN PSD Fixtures

These fixtures are derived from the private `SYCAN HOODIE SET.psd` master and are intended for PSD parser and PSD-to-MP4 integration tests.

| Fixture | Source crop | Size |
|---|---|---:|
| `sycan-front-shirt.psd` | Master artboard `F`, viewport `(0, 0, 3000, 3000)` | 1500 × 1500 |
| `sycan-pants.psd` | Master artboard `P`, viewport `(0, 3100, 3000, 6100)` | 1500 × 1500 |

The fixtures are intentionally lightweight and contain a named group plus a composite pixel layer. They preserve the visual garment output and a minimal PSD layer structure, but they do **not** preserve the complete 469 MB master layer tree, Smart Objects, editable text layers, or adjustment-layer semantics.

The source master is not included in the repository. The derivation source is identified in `fixture-manifest.json` by its SHA-256 checksum. The fixture PSDs use ZIP compression and are below the Git size target.
