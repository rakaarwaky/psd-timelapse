# AES Full Migration Design Spec

> **Date**: 2026-06-30
> **Author**: MiMoCode Agent
> **Status**: Draft

---

## [S1] Problem Statement

The psd-timelapse project has a legacy codebase in `archive/src/` with ~500+ Python files following an old layered architecture. The current `modules/` directory already has significant AES-compliant code, but contains several non-AES files that need migration. The goal is to complete the full migration to AES architecture.

### Current State

| Module | Status | Issues |
|--------|--------|--------|
| `shared/` | AES-compliant | ~65 files, all follow naming conventions |
| `animator/` | AES-compliant | ~62 files, all follow naming conventions |
| `compositor/` | AES-compliant | ~66 files, all follow naming conventions |
| `rendering/` | AES-compliant | ~57 files, all follow naming conventions |
| `system/` | Mostly compliant | ~100+ files, 3 non-AES files identified |
| `api/` | AES-compliant | ~20 files, all follow naming conventions |
| `mcp/` | Mostly compliant | ~9 files, 1 non-AES file identified |
| `cli/` | Empty | Only `__init__.py` exists |

### Non-AES Files Identified

1. `modules/system/src/Adapter_SystemTime.py` → Should be `infrastructure_system_time_adapter.py`
2. `modules/system/src/action_result_factory.py` → No AES prefix
3. `modules/system/src/capabilities_tasks.py` → Missing concept name
4. `modules/mcp/src/graphs/render_graph.py` → Should be `surface_render_graph.py`
5. `modules/cli/src/__init__.py` → Needs to be built out

### Archive Legacy Code

- ~500+ Python files in `archive/src/`
- Follows old layered architecture (taxonomy, contracts, capabilities, infrastructure, surfaces, agent)
- Uses `src.core.*` canonical paths
- Mixed naming conventions (PascalCase and snake_case)

---

## [S2] Solution Overview

### Approach: Phased Migration

We will perform a **phased migration** that:
1. **Phase 1**: Fix non-AES files in existing modules (immediate compliance)
2. **Phase 2**: Build missing CLI module (new functionality)
3. **Phase 3**: Migrate archive code to AES structure (reference implementation)
4. **Phase 4**: Validate and clean up (ensure compliance)

### Key Principles

1. **Preserve existing AES-compliant code** — Don't break what works
2. **Incremental migration** — One module at a time
3. **Maintain functionality** — All existing features must continue to work
4. **Follow AES rules strictly** — Naming, imports, layer boundaries

---

## [S3] Phase 1: Fix Non-AES Files

### Scope

Fix 4 non-AES files in existing modules to achieve full AES compliance.

### Actions

#### 1.1 System Module

**File**: `modules/system/src/Adapter_SystemTime.py`
- **Action**: Rename to `infrastructure_system_time_adapter.py`
- **Reason**: PascalCase violates AES101 (naming convention)
- **Impact**: Update any imports referencing this file

**File**: `modules/system/src/action_result_factory.py`
- **Action**: Rename to `taxonomy_action_result_vo.py` or `capabilities_action_result_builder.py`
- **Reason**: Missing AES prefix violates AES101
- **Decision needed**: Determine if this is taxonomy (data) or capabilities (logic)

**File**: `modules/system/src/capabilities_tasks.py`
- **Action**: Rename to `capabilities_task_processor.py` or similar
- **Reason**: Missing concept name violates AES101
- **Decision needed**: Determine appropriate concept name

#### 1.2 MCP Module

**File**: `modules/mcp/src/graphs/render_graph.py`
- **Action**: Rename to `surface_render_graph.py` or `capabilities_render_graph_builder.py`
- **Reason**: Missing AES prefix violates AES101
- **Decision needed**: Determine if this is surface (UI) or capabilities (logic)

### Verification

After Phase 1, run:
```bash
lint-arwaky-cli check modules/
```

Expected result: Zero AES101/AES102 violations.

---

## [S4] Phase 2: Build CLI Module

### Scope

Create a functional CLI module following AES architecture.

### Current State

- `modules/cli/src/__init__.py` — Empty shell

### Target Structure

```
modules/cli/
├── pyproject.toml
└── src/
    ├── __init__.py
    ├── taxonomy_cli_vo.py              ← CLI value objects
    ├── taxonomy_cli_error.py           ← CLI error types
    ├── contract_cli_port.py            ← CLI output port
    ├── contract_cli_protocol.py        ← CLI input protocol
    ├── capabilities_cli_parser.py      ← Argument parsing logic
    ├── capabilities_cli_formatter.py   ← Output formatting logic
    ├── infrastructure_cli_adapter.py   ← Rich/Click adapter
    ├── agent_cli_orchestrator.py       ← CLI orchestration
    ├── surface_cli_command.py          ← CLI command handler
    └── root_cli_container.py           ← DI wiring
```

### Implementation Steps

1. **Taxonomy Layer**: Define CLI value objects (Command, Argument, Option)
2. **Contract Layer**: Define ports (output) and protocols (input)
3. **Capabilities Layer**: Implement parsing and formatting logic
4. **Infrastructure Layer**: Wrap Rich/Click libraries
5. **Agent Layer**: Orchestrate CLI operations
6. **Surface Layer**: Handle command execution
7. **Root Layer**: Wire dependencies

### Entry Point

```python
# src/root_cli_main_entry.py
"""CLI entry point — bootstraps the application."""

import sys
from modules.cli.src.root_cli_container import CliContainer
from modules.cli.src.surface_cli_command import CliCommand


def main():
    container = CliContainer()
    command = CliCommand(container.orchestrator)
    
    args = sys.argv[1:]
    try:
        result = command.run(args)
        print(result)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
```

---

## [S5] Phase 3: Migrate Archive Code

### Scope

Migrate legacy code from `archive/src/` to `modules/` following AES architecture.

### Strategy

**Do NOT migrate all 500+ files at once.** Instead:

1. **Identify high-value modules** — Focus on core functionality first
2. **Use existing modules as reference** — animator, compositor, rendering already have AES code
3. **Extract, don't copy** — Take only what's needed, don't copy entire legacy modules

### Migration Priority

| Priority | Module | Reason | Est. Files |
|----------|--------|--------|------------|
| 1 | `scripting/` | Core PSD analysis | ~50 |
| 2 | `system/` | Cross-cutting concerns | ~30 |
| 3 | `cli/` | User interface | ~20 |
| 4 | `mcp/` | AI integration | ~15 |
| 5 | `api/` | REST API | ~20 |

### Migration Process Per Module

For each module to migrate:

1. **Audit legacy code** — Identify taxonomy, contracts, capabilities, infrastructure
2. **Create AES structure** — Set up 7-layer file organization
3. **Extract taxonomy** — Move domain types to `taxonomy_*` files
4. **Define contracts** — Create ports, protocols, aggregates
5. **Implement capabilities** — Move business logic
6. **Implement infrastructure** — Create adapters for external dependencies
7. **Create agent** — Build orchestrator
8. **Create surface** — Build entry points
9. **Wire DI** — Create container and entry point
10. **Validate** — Run lint-arwaky-cli check

### Example: Migrating Scripting Module

**Legacy files** (from `archive/src/capabilities/_01_scripting/`):
- `scripting_agent.py` → `agent_scripting_orchestrator.py`
- `scripting_protocol.py` → `contract_scripting_protocol.py`
- `layer_classifier.py` → `capabilities_layer_classifier.py`
- `layer_analyzer.py` → `capabilities_layer_analyzer.py`
- `create_timeline.py` → `capabilities_timeline_generator.py`
- etc.

**New AES structure**:
```
modules/scripting/src/
├── taxonomy_scripting_vo.py
├── taxonomy_scripting_error.py
├── taxonomy_scripting_event.py
├── contract_scripting_port.py
├── contract_scripting_protocol.py
├── contract_scripting_aggregate.py
├── capabilities_layer_classifier.py
├── capabilities_layer_analyzer.py
├── capabilities_timeline_generator.py
├── capabilities_narrative_planner.py
├── infrastructure_psd_adapter.py
├── agent_scripting_orchestrator.py
├── surface_scripting_command.py
└── root_scripting_container.py
```

---

## [S6] Phase 4: Validation & Cleanup

### Validation Steps

1. **Run AES linter**:
   ```bash
   lint-arwaky-cli check modules/
   ```

2. **Run tests**:
   ```bash
   pytest modules/
   ```

3. **Run type checks**:
   ```bash
   mypy modules/
   ruff check modules/
   ```

4. **Verify imports**:
   - No circular dependencies
   - No cross-layer violations
   - All contracts implemented

### Cleanup Steps

1. **Remove duplicate code** — Consolidate shared logic
2. **Update documentation** — Reflect new architecture
3. **Archive old code** — Move migrated code to `archive/migrated/`
4. **Update CI/CD** — Ensure linting runs on all modules

---

## [S7] Risk Assessment

| Risk | Impact | Mitigation |
|------|--------|------------|
| Breaking existing functionality | HIGH | Run tests after each phase |
| Import errors | MEDIUM | Validate imports before committing |
| Missing dependencies | MEDIUM | Check pyproject.toml for each module |
| Circular imports | HIGH | Follow AES import rules strictly |
| Scope creep | MEDIUM | Stick to migration plan, don't add features |

---

## [S8] Success Criteria

- [ ] All modules follow AES naming conventions (AES101, AES102)
- [ ] No cross-layer import violations (AES201)
- [ ] All contracts have implementations (AES403, AES404)
- [ ] All modules have DI containers (AES503, AES504)
- [ ] All surfaces are wired to entry points (AES505, AES506)
- [ ] Tests pass for all modules
- [ ] Lint-arwaky-cli reports zero violations

---

## [S9] Timeline Estimate

| Phase | Duration | Dependencies |
|-------|----------|--------------|
| Phase 1: Fix non-AES files | 1-2 hours | None |
| Phase 2: Build CLI module | 4-6 hours | Phase 1 |
| Phase 3: Migrate archive code | 2-3 days | Phase 1, 2 |
| Phase 4: Validation | 2-4 hours | Phase 3 |
| **Total** | **3-4 days** | — |

---

*Design spec for AES Full Migration — PSD Timelapse Engine*
