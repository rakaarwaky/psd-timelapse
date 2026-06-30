# AES Full Migration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use compose:subagent (recommended) or compose:execute to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Complete the migration of the psd-timelapse project to AES architecture and migrate archive code into compliant modules.

**Architecture:** Keep each feature module aligned to the 7-layer AES structure: `taxonomy_`, `contract_`, `capabilities_`, `infrastructure_`, `agent_`, `surface_`, `root_`. Use existing `modules/*/FRD.md` files as the per-module source of truth for boundaries, contracts, and acceptance criteria.

**Tech Stack:** Python >= 3.9, FastAPI/CLI/MCP surfaces, FFmpeg/Pillow/psd-tools, pytest, ruff, mypy.

## Global Constraints

- Reuse existing FRDs at `modules/*/FRD.md` for module boundaries; do not invent new module responsibilities.
- Entry/bootstrap files must stay at `modules/root_*_main_entry.py`.
- Preserve `packages/` frontend workspace; migration scope is `modules/` and `archive/`.
- Run `lint-arwaky-cli check modules/`, `ruff check modules/`, `mypy modules/`, and `pytest modules/` after each phase.
- Commit at the end of each task with a message scoped to one module/concept.
- Do not introduce bypass comments (`# noqa`, `# type: ignore`) without a follow-up fix task.

---

### Task 1: Audit baseline and shared taxonomy cleanup

**Covers:** shared FRD §4, §9

**Files:**
- Read: `modules/shared/FRD.md`
- Modify: `modules/shared/src/common/taxonomy_*` files with wrong field names or duplicate types
- Create: `modules/shared/src/common/taxonomy_timeline_action_vo.py`, `modules/shared/src/common/taxonomy_timeline_vo.py`
- Test: `modules/shared/tests/test_timeline_types.py`

**Interfaces:**
- Consumes: shared FRD cross-cutting types table
- Produces: canonical shared VO set used by scripting, animator, compositor, rendering, system

- [ ] **Step 1: Write the failing test**

```python
# modules/shared/tests/test_timeline_types.py
from modules.shared.src.common.taxonomy_timeline_action_vo import TimelineActionVo
from modules.shared.src.common.taxonomy_timeline_vo import TimelineVo

def test_timeline_action_vo_fields():
    action = TimelineActionVo(
        layer_id="layer-1",
        start_time=0.0,
        duration=2.0,
        reveal_style="BRUSH",
    )
    assert action.layer_id == "layer-1"
    assert action.start_time == 0.0
    assert action.duration == 2.0
    assert action.reveal_style == "BRUSH"

def test_timeline_vo_defaults():
    timeline = TimelineVo(total_duration=10.0, fps=30, actions=[])
    assert timeline.total_duration == 10.0
    assert timeline.fps == 30
    assert timeline.actions == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest modules/shared/tests/test_timeline_types.py -v`
Expected: FAIL with import or attribute errors

- [ ] **Step 3: Write minimal implementation**

Create `taxonomy_timeline_action_vo.py` and `taxonomy_timeline_vo.py` with immutable dataclasses exposing `layer_id`, `start_time`, `duration`, `reveal_style` and `total_duration`, `fps`, `actions`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest modules/shared/tests/test_timeline_types.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/shared/src/common/taxonomy_timeline_action_vo.py \
     modules/shared/src/common/taxonomy_timeline_vo.py \
     modules/shared/tests/test_timeline_types.py
git commit -m "feat(shared): add canonical TimelineActionVo and TimelineVo"
```

---

### Task 2: Scripting module contract and orchestrator alignment

**Covers:** scripting FRD §1, §3, §6, §9

**Files:**
- Modify: `modules/scripting/src/contract_scripting_protocol.py`
- Modify: `modules/scripting/src/contract_psd_reader_port.py`
- Modify: `modules/scripting/src/contract_scripting_aggregate.py`
- Modify: `modules/scripting/src/agent_scripting_orchestrator.py`
- Test: `modules/scripting/tests/test_scripting_contracts.py`

**Interfaces:**
- Consumes: `taxonomy_scripting_*`, shared `Layer`, `Timeline`
- Produces: `contract_scripting_protocol.py`, `contract_psd_reader_port.py`, `contract_scripting_aggregate.py`

- [ ] **Step 1: Write the failing test**

```python
# modules/scripting/tests/test_scripting_contracts.py
from modules.scripting.src.contract_psd_reader_port import PsdReaderPort
from modules.scripting.src.contract_scripting_protocol import (
    LayerAnalyzerProtocol,
    LayerClassifierProtocol,
    NarrativeResolverProtocol,
    TimelineBuilderProtocol,
)
from modules.scripting.src.contract_scripting_aggregate import ScriptingAggregate
from modules.shared.src.common.taxonomy_document_vo import DocumentVo

class FakeReader:
    def read(self, path: str) -> DocumentVo:
        raise NotImplementedError

def test_psd_reader_port_contract():
    assert hasattr(PsdReaderPort, "read")

def test_scripting_aggregate_signature():
    assert hasattr(ScriptingAggregate, "build_timeline")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest modules/scripting/tests/test_scripting_contracts.py -v`
Expected: FAIL with missing or mismatched methods

- [ ] **Step 3: Write minimal implementation**

Refactor `contract_scripting_protocol.py` to four protocols using shared VOs only; refactor `contract_psd_reader_port.py` to `read(path: str) -> DocumentVo`; refactor `contract_scripting_aggregate.py` to one `build_timeline(path: str)` facade; update `agent_scripting_orchestrator.py` to depend only on contracts/taxonomy.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest modules/scripting/tests/test_scripting_contracts.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/scripting/src/contract_scripting_protocol.py \
     modules/scripting/src/contract_psd_reader_port.py \
     modules/scripting/src/contract_scripting_aggregate.py \
     modules/scripting/src/agent_scripting_orchestrator.py \
     modules/scripting/tests/test_scripting_contracts.py
git commit -m "refactor(scripting): align contracts and orchestrator to FRD"
```

---

### Task 3: Animator module protocol and capability cleanup

**Covers:** animator FRD §3, §6, §9

**Files:**
- Modify: `modules/animator/src/contract_animator_protocol.py`
- Modify: `modules/animator/src/contract_animation_protocol.py`
- Modify: `modules/animator/src/agent_animator_orchestrator.py`
- Create: `modules/animator/tests/test_animator_contracts.py`

**Interfaces:**
- Consumes: shared `Timeline`, `TimelineAction`
- Produces: animator contracts and orchestrator wiring

- [ ] **Step 1: Write the failing test**

```python
# modules/animator/tests/test_animator_contracts.py
from modules.animator.src.contract_animator_protocol import AnimatorProtocol
from modules.animator.src.contract_animation_protocol import AnimationProtocol

def test_animator_protocol_methods():
    assert hasattr(AnimatorProtocol, "generate_states")

def test_animation_protocol_methods():
    assert hasattr(AnimationProtocol, "interpolate")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest modules/animator/tests/test_animator_contracts.py -v`
Expected: FAIL

- [ ] **Step 3: Write minimal implementation**

Normalize protocol signatures to shared types only; remove direct infra imports from orchestrator.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest modules/animator/tests/test_animator_contracts.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/animator/src/contract_animator_protocol.py \
     modules/animator/src/contract_animation_protocol.py \
     modules/animator/src/agent_animator_orchestrator.py \
     modules/animator/tests/test_animator_contracts.py
git commit -m "refactor(animator): normalize protocols and orchestrator imports"
```

---

### Task 4: Compositor module contract and surface boundary enforcement

**Covers:** compositor FRD §3, §6, §9

**Files:**
- Modify: `modules/compositor/src/contract_compositor_protocol.py`
- Modify: `modules/compositor/src/agent_compositor_orchestrator.py`
- Modify: `modules/compositor/src/agent_frame_coordinator.py`
- Create: `modules/compositor/tests/test_compositor_contracts.py`

**Interfaces:**
- Consumes: animator `AnimationState`, shared `FrameBuffer` concepts
- Produces: compositor contract boundaries and orchestrator roles

- [ ] **Step 1: Write the failing test**

```python
# modules/compositor/tests/test_compositor_contracts.py
from modules.compositor.src.contract_compositor_protocol import CompositorProtocol

def test_compositor_protocol_signature():
    assert hasattr(CompositorProtocol, "compose")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest modules/compositor/tests/test_compositor_contracts.py -v`
Expected: FAIL

- [ ] **Step 3: Write minimal implementation**

Update protocol to shared VOs and remove any route/surface logic from agent files.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest modules/compositor/tests/test_compositor_contracts.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/compositor/src/contract_compositor_protocol.py \
     modules/compositor/src/agent_compositor_orchestrator.py \
     modules/compositor/src/agent_frame_coordinator.py \
     modules/compositor/tests/test_compositor_contracts.py
git commit -m "refactor(compositor): enforce contract boundaries in agent files"
```

---

### Task 5: Rendering module orchestrator consolidation and contract alignment

**Covers:** rendering FRD §3, §6, §9

**Files:**
- Modify: `modules/rendering/src/contract_rendering_protocol.py`
- Modify: `modules/rendering/src/agent_rendering_orchestrator.py`
- Modify: `modules/rendering/src/agent_render_orchestrator.py`
- Modify: `modules/rendering/src/agent_render_loop_runner.py`
- Modify: `modules/rendering/src/agent_pipeline_manager.py`
- Create: `modules/rendering/tests/test_rendering_contracts.py`

**Interfaces:**
- Consumes: shared `RenderConfig`, `ProgressEvent`
- Produces: single orchestration path through one orchestrator entrypoint

- [ ] **Step 1: Write the failing test**

```python
# modules/rendering/tests/test_rendering_contracts.py
from modules.rendering.src.contract_rendering_protocol import RenderingProtocol

def test_rendering_protocol_signature():
    assert hasattr(RenderingProtocol, "render")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest modules/rendering/tests/test_rendering_contracts.py -v`
Expected: FAIL

- [ ] **Step 3: Write minimal implementation**

Collapse duplicate orchestrator wrappers into one `agent_rendering_orchestrator.py` path; update protocol to shared VO inputs.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest modules/rendering/tests/test_rendering_contracts.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/rendering/src/contract_rendering_protocol.py \
     modules/rendering/src/agent_rendering_orchestrator.py \
     modules/rendering/src/agent_render_orchestrator.py \
     modules/rendering/src/agent_render_loop_runner.py \
     modules/rendering/src/agent_pipeline_manager.py \
     modules/rendering/tests/test_rendering_contracts.py
git commit -m "refactor(rendering): align protocol and consolidate orchestrator"
```

---

### Task 6: System module cross-cutting port/protocol cleanup

**Covers:** system FRD §3, §6, §9

**Files:**
- Modify: `modules/system/src/contract_protocol.py`
- Modify: `modules/system/src/contract_system_protocol.py`
- Modify: `modules/system/src/contract_interfaces.py`
- Create: `modules/system/tests/test_system_contracts.py`

**Interfaces:**
- Consumes: shared `Config`, `Event`, `Job`
- Produces: canonical system contracts used by api/cli/mcp

- [ ] **Step 1: Write the failing test**

```python
# modules/system/tests/test_system_contracts.py
from modules.system.src.contract_system_protocol import SystemProtocol

def test_system_protocol_methods():
    assert hasattr(SystemProtocol, "dispatch")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest modules/system/tests/test_system_contracts.py -v`
Expected: FAIL

- [ ] **Step 3: Write minimal implementation**

Unify contract naming and ensure taxonomy-only primitive avoidance.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest modules/system/tests/test_system_contracts.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/system/src/contract_protocol.py \
     modules/system/src/contract_system_protocol.py \
     modules/system/src/contract_interfaces.py \
     modules/system/tests/test_system_contracts.py
git commit -m "refactor(system): normalize cross-cutting contracts"
```

---

### Task 7: API/MCP/CLI surface role enforcement and root entry wiring

**Covers:** api FRD §6, cli FRD §6, mcp FRD §6

**Files:**
- Modify: `modules/root_api_main_entry.py`
- Modify: `modules/root_cli_main_entry.py`
- Modify: `modules/root_mcp_main_entry.py`
- Modify: `modules/api/src/surface_api_main.py`
- Modify: `modules/cli/src/root_cli_container.py`
- Create: `modules/api/tests/test_api_entry.py`, `modules/cli/tests/test_cli_entry.py`

**Interfaces:**
- Consumes: scripting/rendering/system aggregates via root containers
- Produces: compliant entry points and surface boundaries

- [ ] **Step 1: Write the failing test**

```python
# modules/api/tests/test_api_entry.py
def test_api_entry_imports():
    from modules.root_api_main_entry import create_app
    assert callable(create_app)

# modules/cli/tests/test_cli_entry.py
def test_cli_entry_imports():
    from modules.root_cli_main_entry import main
    assert callable(main)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest modules/api/tests/test_api_entry.py modules/cli/tests/test_cli_entry.py -v`
Expected: FAIL

- [ ] **Step 3: Write minimal implementation**

Make root entries import only taxonomy/contract/aggregate and call container factories; remove business logic from routers/tools/commands.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest modules/api/tests/test_api_entry.py modules/cli/tests/test_cli_entry.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/root_api_main_entry.py \
     modules/root_cli_main_entry.py \
     modules/root_mcp_main_entry.py \
     modules/api/src/surface_api_main.py \
     modules/cli/src/root_cli_container.py \
     modules/api/tests/test_api_entry.py \
     modules/cli/tests/test_cli_entry.py
git commit -m "refactor(surfaces): enforce root/surface role boundaries"
```

---

### Task 8: Archive migration into compliant modules

**Covers:** PRD pipeline, system FRD §3, scripting FRD §3

**Files:**
- Read: `archive/src/taxonomy/**`, `archive/src/contracts/**`, `archive/src/infrastructure/**`
- Create: migration files in target modules under AES naming
- Modify: target module containers/imports as needed
- Test: one smoke test per migrated archive concern

**Interfaces:**
- Consumes: archive source of truth
- Produces: live compliant replacements under `modules/`

- [ ] **Step 1: Write the failing test**

```python
# modules/system/tests/test_archive_migration_smoke.py
def test_document_loader_migrated():
    from modules.system.src.infrastructure_psd_document_loader import PsdDocumentLoader
    assert PsdDocumentLoader is not None
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest modules/system/tests/test_archive_migration_smoke.py -v`
Expected: FAIL

- [ ] **Step 3: Write minimal implementation**

Migrate selected archive contracts/taxonomy/infrastructure into existing module layer prefixes; keep one concern per file.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest modules/system/tests/test_archive_migration_smoke.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/system/src/infrastructure_psd_document_loader.py \
     modules/system/tests/test_archive_migration_smoke.py
git commit -m "feat(system): migrate archive document loader to AES module"
```

---

### Task 9: Lint, tests, and acceptance pass

**Covers:** all FRDs §9

**Files:**
- Modify: project lint/test configs only if needed
- Test: full module test suite

**Interfaces:**
- Consumes: Tasks 1-8 deliverables
- Produces: validated green baseline

- [ ] **Step 1: Run lint checks**

Run: `lint-arwaky-cli check modules/ && ruff check modules/ && mypy modules/`
Expected: zero CRITICAL/HIGH violations

- [ ] **Step 2: Run module tests**

Run: `pytest modules/ -q`
Expected: green or documented skipped tests only

- [ ] **Step 3: Fix violations**

Patch any import, naming, or role violations found.

- [ ] **Step 4: Re-run checks**

Repeat lint and pytest until clean.

- [ ] **Step 5: Commit**

```bash
git add .
git commit -m "chore: AES migration validation pass"
```

## See Also

| Document | Role |
|----------|------|
| [RULES_AES.md](RULES_AES.md) | 24 AES rules being enforced during migration |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Target 7-layer hierarchy, dependency direction, naming philosophy |
| [MIGRATION_PYTHON.md](MIGRATION_PYTHON.md) | Python migration steps — phases 0-8 |
| [MIGRATION_TYPESCRIPT.md](MIGRATION_TYPESCRIPT.md) | TypeScript migration steps — phases 0-8 |
| [SKILL.md](SKILL.md) | lint-arwaky CLI used to validate migration compliance |
