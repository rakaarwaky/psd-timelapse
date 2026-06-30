# AES Full Migration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use compose:subagent (recommended) or compose:execute to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Complete the migration of the psd-timelapse project to AES architecture and migrate selected archive code, using the existing audit doc and test suite instead of the deleted custom linter.

**Architecture:** Fix AES violations in existing `modules/` files, migrate selected `archive/` code into the modern `modules/` layout, and verify with `pytest` plus manual import-boundary checks.

**Tech Stack:** Python 3.9+, pytest, mypy, existing `modules/` and `archive/` trees.

## Global Constraints

- All changes must follow `[layer]_[concept]_[suffix]` naming per AES101/AES102.
- Import boundaries per AES201 remain CRITICAL — no cross-layer violations.
- No business logic in taxonomy, no I/O in capabilities, no direct imports of infrastructure/capabilities by agent/surface.
- Tests must pass after every task; do not break existing green tests.
- Archive migration is selective — only migrate code that is wired and tested; dead archive code stays in `archive/`.
- Verification uses `pytest`/`mypy` and manual import-boundary inspection; do not recreate `lint-arwaky-cli`.

---

### Task 1: Audit & Baseline

**Covers:** FRD §6, RULES_AES.md, ARCHITECTURE.md §Layer Hierarchy

**Files:**
- Read: `RULES_AES.md`, `ARCHITECTURE.md`, `AGENTS.md`
- Read: `modules/*/FRD.md` (all 9 modules)
- Created: `docs/compose/plans/2026-06-30-aes-migration-audit.md`

**Status:** Done

- [x] Authority docs confirmed
- [x] All 9 FRDs read
- [x] Audit checklist written
- [x] Baseline test state recorded
- [x] Committed

---

### Task 2: Fix shared module violations

**Covers:** shared/FRD.md §1-9

**Files:**
- Read/modify: `modules/shared/src/common/*.py`
- Test: `tests/_01_unit/taxonomy/`, `tests/_01_unit/taxonomy/vo/`

**Interfaces:**
- Consumes: audit checklist
- Produces: cleaner shared module with fewer naming/import/role issues

- [ ] **Step 1: Inspect current shared files and violations**

Run: `pytest tests/_01_unit/taxonomy/ -q`
Run: `mypy modules/shared/src/common/ --ignore-missing-imports`
Manually inspect `modules/shared/src/common/` for AES101/102 naming and AES201 import issues.

- [ ] **Step 2: Fix naming violations**

Rename files that do not follow `[layer]_[concept]_[suffix].py`, and update all importers.

- [ ] **Step 3: Fix import violations**

Remove cross-layer imports from taxonomy/contract files and relocate misplaced types if needed.

- [ ] **Step 4: Fix taxonomy role violations**

Replace primitive misuse in taxonomy entity/error/event files with existing VOs or minimal new VOs.

- [ ] **Step 5: Run tests**

Run: `pytest tests/_01_unit/taxonomy/ -v`

- [ ] **Step 6: Run type check**

Run: `mypy modules/shared/src/common/ --ignore-missing-imports`

- [ ] **Step 7: Commit**

```bash
git add modules/shared/src/common/ tests/_01_unit/taxonomy/
git commit -m "fix: resolve AES violations in shared module"
```

---

### Task 3: Fix scripting module violations

**Covers:** scripting/FRD.md §1-9

**Files:**
- Read/modify: `modules/scripting/src/*.py`
- Test: `tests/_01_unit/capabilities/test_scripting.py`

**Interfaces:**
- Consumes: audit checklist, cleaner shared module
- Produces: cleaner scripting module

- [ ] **Step 1: Inspect violations**

Run: `pytest tests/_01_unit/capabilities/test_scripting.py -q`
Manually inspect `modules/scripting/src/` for naming, import, and role issues.

- [ ] **Step 2: Fix naming/import/role violations**

Apply renames, import fixes, and capability/agent boundary adjustments.

- [ ] **Step 3: Run tests**

Run: `pytest tests/_01_unit/capabilities/test_scripting.py -v`

- [ ] **Step 4: Run type check**

Run: `mypy modules/scripting/src --ignore-missing-imports`

- [ ] **Step 5: Commit**

```bash
git add modules/scripting/src/ tests/_01_unit/capabilities/test_scripting.py
git commit -m "fix: resolve AES violations in scripting module"
```

---

### Task 4: Fix animator module violations

**Covers:** animator/FRD.md §1-9

**Files:**
- Read/modify: `modules/animator/src/*.py`
- Test: `tests/_01_unit/capabilities/test_animator.py`, `tests/_01_unit/core/test_animator_agent.py`

- [ ] **Step 1: Inspect violations**

Run: `pytest tests/_01_unit/capabilities/test_animator.py tests/_01_unit/core/test_animator_agent.py -q`

- [ ] **Step 2: Fix naming/import/role violations**

- [ ] **Step 3: Run tests**

Run: `pytest tests/_01_unit/capabilities/test_animator.py tests/_01_unit/core/test_animator_agent.py -v`

- [ ] **Step 4: Run type check**

Run: `mypy modules/animator/src --ignore-missing-imports`

- [ ] **Step 5: Commit**

```bash
git add modules/animator/src/ tests/_01_unit/capabilities/test_animator.py tests/_01_unit/core/test_animator_agent.py
git commit -m "fix: resolve AES violations in animator module"
```

---

### Task 5: Fix compositor module violations

**Covers:** compositor/FRD.md §1-9

**Files:**
- Read/modify: `modules/compositor/src/*.py`
- Test: `tests/_01_unit/capabilities/test_compositor.py`, `tests/_01_unit/core/test_compositor_agent.py`

- [ ] **Step 1: Inspect violations**

Run: `pytest tests/_01_unit/capabilities/test_compositor.py tests/_01_unit/core/test_compositor_agent.py -q`

- [ ] **Step 2: Fix naming/import/role violations**

- [ ] **Step 3: Run tests**

Run: `pytest tests/_01_unit/capabilities/test_compositor.py tests/_01_unit/core/test_compositor_agent.py -v`

- [ ] **Step 4: Run type check**

Run: `mypy modules/compositor/src --ignore-missing-imports`

- [ ] **Step 5: Commit**

```bash
git add modules/compositor/src/ tests/_01_unit/capabilities/test_compositor.py tests/_01_unit/core/test_compositor_agent.py
git commit -m "fix: resolve AES violations in compositor module"
```

---

### Task 6: Fix rendering module violations

**Covers:** rendering/FRD.md §1-9

**Files:**
- Read/modify: `modules/rendering/src/*.py`
- Test: `tests/_01_unit/capabilities/test_rendering_capability.py`

- [ ] **Step 1: Inspect violations**

Run: `pytest tests/_01_unit/capabilities/test_rendering_capability.py -q`

- [ ] **Step 2: Fix naming/import/role violations**

- [ ] **Step 3: Run tests**

Run: `pytest tests/_01_unit/capabilities/test_rendering_capability.py -v`

- [ ] **Step 4: Run type check**

Run: `mypy modules/rendering/src --ignore-missing-imports`

- [ ] **Step 5: Commit**

```bash
git add modules/rendering/src/ tests/_01_unit/capabilities/test_rendering_capability.py
git commit -m "fix: resolve AES violations in rendering module"
```

---

### Task 7: Fix system module violations

**Covers:** system/FRD.md §1-9

**Files:**
- Read/modify: `modules/system/src/*.py`
- Test: `tests/_01_unit/capabilities/test_system.py`

- [ ] **Step 1: Inspect violations**

Run: `pytest tests/_01_unit/capabilities/test_system.py -q`

- [ ] **Step 2: Fix naming/import/role violations**

- [ ] **Step 3: Run tests**

Run: `pytest tests/_01_unit/capabilities/test_system.py -v`

- [ ] **Step 4: Run type check**

Run: `mypy modules/system/src --ignore-missing-imports`

- [ ] **Step 5: Commit**

```bash
git add modules/system/src/ tests/_01_unit/capabilities/test_system.py
git commit -m "fix: resolve AES violations in system module"
```

---

### Task 8: Fix api/cli/mcp surface violations

**Covers:** api/FRD.md, cli/FRD.md, mcp/FRD.md

**Files:**
- Read/modify: `modules/api/src/*.py`, `modules/cli/src/*.py`, `modules/mcp/src/*.py`
- Test: `tests/_03_integration/`

- [ ] **Step 1: Inspect violations**

Run: `pytest tests/_03_integration/ -q`

- [ ] **Step 2: Fix api violations**

Focus on agent/surface role and import-boundary cleanup.

- [ ] **Step 3: Fix cli violations**

- [ ] **Step 4: Fix mcp violations**

- [ ] **Step 5: Run integration tests**

Run: `pytest tests/_03_integration/ -v`

- [ ] **Step 6: Run type check**

Run: `mypy modules/api/src modules/cli/src modules/mcp/src --ignore-missing-imports`

- [ ] **Step 7: Commit**

```bash
git add modules/api/src/ modules/cli/src/ modules/mcp/src/
git commit -m "fix: resolve AES violations in api/cli/mcp modules"
```

---

### Task 9: Migrate archive code — infrastructure adapters

**Covers:** RULES_AES.md, ARCHITECTURE.md §Infrastructure

**Files:**
- Read: `archive/src/infrastructure/_03_external/*.py`
- Modify/create: `modules/*/src/infrastructure_*_adapter.py`
- Test: `tests/_01_unit/infrastructure/`

- [ ] **Step 1: Identify adapters to migrate**

Prioritize missing modern equivalents: PSD reader, FFmpeg/video, Pillow composition/render.

- [ ] **Step 2: Write failing test**

For each missing adapter, add an import/contract test.

- [ ] **Step 3: Port adapter code**

Copy implementation from `archive/`, rename to AES naming, adapt imports to modern shared types.

- [ ] **Step 4: Wire adapter in container**

Update the relevant `root_*_container.py` if the module has one.

- [ ] **Step 5: Run tests and type check**

Run: `pytest tests/_01_unit/infrastructure/ -q`
Run: `mypy <module>/src --ignore-missing-imports`

- [ ] **Step 6: Commit**

Repeat per adapter.

---

### Task 10: Migrate archive code — core domain models

**Covers:** shared/FRD.md, RULES_AES.md

**Files:**
- Read: `archive/src/taxonomy/*.py`, `archive/src/core/_01_taxonomy/**/*.py`
- Modify: `modules/shared/src/common/taxonomy_*.py`
- Test: `tests/_01_unit/taxonomy/vo/`, `tests/_01_unit/taxonomy/entities/`

- [ ] **Step 1: Identify missing VOs/entities**

Compare archive taxonomy with modern shared types.

- [ ] **Step 2: Write failing test**

- [ ] **Step 3: Port or extend VO/entity**

- [ ] **Step 4: Run tests and type check**

- [ ] **Step 5: Commit**

---

### Task 11: Migrate archive code — capabilities/agents

**Covers:** scripting/FRD.md, animator/FRD.md, compositor/FRD.md, rendering/FRD.md

**Files:**
- Read: `archive/src/capabilities/**/*.py`, `archive/src/agent/**/*.py`
- Modify: `modules/*/src/capabilities_*.py`, `modules/*/src/agent_*.py`
- Test: feature-specific unit tests

- [ ] **Step 1: Identify valuable archive capabilities**

Focus on wired, tested behavior missing from modern modules.

- [ ] **Step 2: Write failing test**

- [ ] **Step 3: Port capability/agent**

- [ ] **Step 4: Wire in orchestrator/container if needed**

- [ ] **Step 5: Run tests and type check**

- [ ] **Step 6: Commit**

---

### Task 12: Final verification & documentation

**Covers:** All FRDs, RULES_AES.md

**Files:**
- Modify: `docs/compose/plans/2026-06-30-aes-migration-audit.md`
- Test: full test suite

- [ ] **Step 1: Run focused regression tests**

Run: `pytest tests/_01_unit/ tests/_03_integration/ -q`

- [ ] **Step 2: Run type checks**

Run: `mypy modules/ --ignore-missing-imports`

- [ ] **Step 3: Update audit document**

Fill checklist items, note remaining violations or accepted exceptions.

- [ ] **Step 4: Commit**

```bash
git add docs/compose/plans/2026-06-30-aes-migration-audit.md
git commit -m "docs: finalize AES migration audit"
```
