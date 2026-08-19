# PSD Timelapse

> A local sequential controller that converts one PSD file into one cinematic H.264 MP4.

**Status:** P0 integration hardening; local dashboard controller remains the target product surface.

## Product Boundary

PSD Timelapse is not a SaaS platform and not a batch-processing service. One controller accepts one PSD, executes the pipeline sequentially, and produces one MP4. Only one render may be active at a time.

The product contract is:

```text
one PSD → one sequential controller → one MP4
```

Batch jobs, parallel workers, scheduler/distributed-lock orchestration, public REST API, JWT, rate limiting, multi-tenant storage, and cloud deployment are out of scope. MCP is a P1 integration after P0; the CLI is a developer utility.

## Pipeline

```text
PSD
  ↓
Scripting   parse, validate, classify, sequence, write manifest
  ↓
Animator   generate drag, brush, and camera keyframes
  ↓
Compositor compose layers, apply masks, z-order, camera, letterbox
  ↓
Rendering  hand frames to FFmpeg and report progress
  ↓
H.264 MP4
```

The controller exposes these states:

```text
IDLE → VALIDATING → PLANNING → ANIMATING → COMPOSITING → ENCODING → COMPLETED
```

A failed render becomes `FAILED`; caller cancellation becomes `CANCELLED`. A second render request is rejected while an active state is in progress.

## Layer Ordering Rule

The source of truth for layer order is the PSD file itself. The bottom-most layer in the PSD is treated as the base/mockup and is animated/revealed first. Each layer above it is then animated/revealed one by one in file order. Users control order by reordering layers in Photoshop before export.

Fixture example: the checked-in SYCAN hoodie PSD has bottom-to-top layer order `mockup only hoodie`, `design left`, `design right`, `design center`. That means the expected execution order is base first, then left, then right, then center. Any documentation that names specific layers is a fixture example only; it does not create a universal layer-name requirement.

## Repository Structure

```text
psd-timelapse/
├── modules/
│   ├── shared/       Shared contracts, taxonomy, value objects, and domain errors
│   ├── scripting/    One ScriptingOrchestrator: PSD parsing, classification, timing, manifest
│   ├── animator/    Drag, brush, motion, easing, and camera manifest generation
│   ├── compositor/  Manifest-driven frame composition, masks, z-order, letterbox
│   ├── system/      Local configuration, logging, progress, and controller concerns
│   ├── cli/         Thin developer command surface
│   └── api/         Planned local dashboard transport contract
├── tests/            End-to-end and shared integration tests
├── assets/           Checked-in visual assets and fixtures
├── PRD.md            Product requirements: what and why
├── ARCHITECTURE.md   AES structure and dependency direction
└── modules/*/FRD.md  Module behavior: how each feature works
```

The repository follows the AES role prefixes `root_`, `surface_`, `agent_`, `capabilities_`, `contract_`, and `taxonomy_`. New code must follow the current `capabilities_*` naming standard; do not introduce the retired `infrastructure_*` prefix.

## Prerequisites

Use Python 3.14, `uv`, FFmpeg, and a working C/C++ build environment for any native dependencies required by the PSD libraries. The checked-in CI environment uses the repository virtual environment at `.venv-ci`.

## Quick Start

```bash
git clone https://github.com/rakaarwaky/psd-timelapse.git
cd psd-timelapse
uv sync
```

Run the root CLI help:

```bash
uv run psd-timelapse --help
# or
python modules/root_cli_main_entry.py --help
```

## Developer Commands

The actual dispatcher supports the following commands:

| Command | Purpose |
|---|---|
| `python modules/root_cli_main_entry.py scripting parse <file.psd>` | Print parsed layer names |
| `python modules/root_cli_main_entry.py scripting classify <file.psd>` | Print layer classifications |
| `python modules/root_cli_main_entry.py scripting validate <file.psd>` | Print PSD dimensions and layer count |
| `python modules/root_cli_main_entry.py scripting run-pipeline <file.psd>` | Generate a scripting manifest |
| `python modules/root_cli_main_entry.py animator <file.psd\|manifest.json>` | Generate or inspect animator output |
| `python modules/root_cli_main_entry.py compositor compose <file.psd> --output out.mp4` | Invoke compositor utility |
| `python modules/root_cli_main_entry.py system status` | Inspect local system status |
| `python modules/root_cli_main_entry.py <file.psd>` | Use the default PSD shorthand path |

The CLI is intended for diagnosis and development. The `scripting` commands delegate to the same `ScriptingOrchestrator` main stream; they must not create a second timeline or validation pipeline. The future local dashboard must call the same sequential controller rather than implement a second pipeline.

## Testing and Quality Gates

Run the complete local test suite:

```bash
uv run pytest modules/ tests/ -q
```

Run static and security checks:

```bash
uv run ruff check modules/
uv run mypy --explicit-package-bases --ignore-missing-imports modules/scripting/src modules/shared/src
uv run bandit -q -r modules
```

Run the repository-specific AES scan and package validation:

```bash
lint-arwaky-cli scan .
uv lock --check
uv build
```

No bypass comments are allowed. Do not add `# noqa`, `# type: ignore`, or `# nosec` to suppress a finding; fix the underlying issue.

## Configuration

The controller uses local configuration only; no remote account or cloud config is required. Default paths and settings are managed by the `system` module. Use the local CLI to inspect or change config:

| Command | Purpose |
|---|---|
| `python modules/root_cli_main_entry.py system config get` | Show current config |
| `python modules/root_cli_main_entry.py system config load` | Load local config |
| `python modules/root_cli_main_entry.py system config save` | Save local config |

Input must be a single `.psd` file per run. Output MP4 is written to the local output path managed by the system module.

## Documentation Map

| Document | Audience | Focus |
|---|---|---|
| [PRD.md](PRD.md) | Stakeholders and product/engineering leads | Product scope, priorities, non-goals, and Definition of Done |
| [modules/scripting/FRD.md](modules/scripting/FRD.md) | Scripting engineers and QA | PSD analysis, ordering, classification, and manifest contract |
| [modules/animator/FRD.md](modules/animator/FRD.md) | Animator engineers and QA | Drag, brush mask, camera, and keyframe contract |
| [modules/compositor/FRD.md](modules/compositor/FRD.md) | Compositor engineers and QA | Frame composition, masks, z-order, letterbox, and encoding handoff |
| [modules/system/FRD.md](modules/system/FRD.md) | Controller and platform engineers | State, progress, cancellation, and local configuration |
| [modules/api/FRD.md](modules/api/FRD.md) | Dashboard engineers | Planned local transport boundary |
| [modules/cli/FRD.md](modules/cli/FRD.md) | Developer-tool maintainers | Actual CLI commands and delegation rules |
| [modules/shared/FRD.md](modules/shared/FRD.md) | All engineers | Shared contracts, taxonomy, and handoff invariants |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Engineers | AES layers and dependency direction |
| [AGENTS.md](AGENTS.md) | Contributors and automation | Repository operating rules and commands |

The documentation relationship is:

> **PRD (what/why) → FRD (functional how) → README (how to run and contribute).**

## Contributing

Work from a branch based on `develop`. Keep changes focused, document contract changes before implementation, run the full local quality gates, and open a pull request targeting `develop`. Do not auto-merge user PRs.

## License

No license has been declared in the repository yet. Treat the project as source-available for development until an explicit license is added.

## References

[1]: https://github.com/rakaarwaky/psd-timelapse "PSD Timelapse repository"

[2]: https://github.com/rakaarwaky/psd-timelapse/blob/develop/PRD.md "Product requirements"

[3]: https://github.com/rakaarwaky/psd-timelapse/blob/develop/ARCHITECTURE.md "AES architecture"
