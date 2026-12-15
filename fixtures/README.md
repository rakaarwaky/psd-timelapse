# SYCAN PSD Fixtures

These fixtures are derived from the private `SYCAN HOODIE SET.psd` master and are intended for PSD parser and PSD-to-MP4 integration tests.

| Fixture               |
| --------------------- |
| `fixture-simple.psd`  |
| `fixture-complex.psd` |

## Invalid-input fixtures

These exercise the reject paths so the tests read real bytes through `psd-tools`
instead of asserting through mocks.

| Fixture | Contents | Used by |
|---|---|---|
| `corrupt.psd` | First 64 bytes of `sycan-pants.psd`: a valid `8BPS` signature with a truncated header and no layer or image sections | Scripting negative paths (`PsdParseError`) |
| `empty.psd` | Valid PSD written by `psd-tools` (`PSDImage.new("RGB", (32, 32))`): correct header, 32 × 32 canvas, **zero** layers | Scripting FR-001 ("no usable layers" rejection) |
