# Issue #12: VO Lint Compliance — Refactor 19 taxonomy*_vo.py to 0 Findings

> **For agentic workers:** REQUIRED SUB-SKILL: Use compose:subagent (recommended) or compose:execute to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Achieve 0 lint findings across all 19 `taxonomy*_vo.py` files in `modules/shared/src/` by refactoring code (not relaxing config).

**Architecture:** Mechanical refactor — remove dead imports, replace `Any` with `object`, convert empty class bodies to type aliases, delete orphan classes. No behavioral changes. Safety verified via AST grep.

**Tech Stack:** Python 3, lint-arwaky-cli, pytest

## Global Constraints

- Config `lint_arwaky.config.python.yaml` left **unchanged** — compliance by refactor only
- `WorldId("w1")` / `LayerId("l1")` must still work (type alias, not deleted)
- `from __future__ import annotations` removed only where no forward-refs depend on it
- All existing tests must pass after refactor

---

### Task 1: Remove `from __future__ import annotations` from all 19 VO files

**Covers:** AES203 (unused import), AES204 (bad import intent)

**Files:**
- Modify: all 19 `taxonomy*_vo.py` files (line 3 in each)

**Safety:** AST scan confirmed 0 forward references that depend on lazy evaluation in any of these files. Removing the import is safe — no `NameError` at import time.

- [ ] **Step 1: Remove `from __future__ import annotations` from common/ files**

```bash
# Files to edit (remove line 3: "from __future__ import annotations"):
# modules/shared/src/common/taxonomy_common_vo.py
# modules/shared/src/common/taxonomy_base_vo.py
```

Edit `modules/shared/src/common/taxonomy_common_vo.py` — delete line 3 (`from __future__ import annotations`) and the blank line after it (line 4), so the file starts with the `# PURPOSE:` comment followed by imports.

Edit `modules/shared/src/common/taxonomy_base_vo.py` — same: delete line 3 and the blank line after it.

- [ ] **Step 2: Remove `from __future__ import annotations` from animator/ files**

```bash
# modules/shared/src/animator/taxonomy_animator_camera_vo.py
# modules/shared/src/animator/taxonomy_animator_vo.py
```

Same pattern: delete line 3 + trailing blank line in each.

- [ ] **Step 3: Remove `from __future__ import annotations` from rendering/ files**

```bash
# modules/shared/src/rendering/taxonomy_rendering_config_vo.py
```

Delete line 3 + trailing blank line.

- [ ] **Step 4: Remove `from __future__ import annotations` from scripting/ files**

```bash
# modules/shared/src/scripting/taxonomy_scripting_analysis_vo.py
# modules/shared/src/scripting/taxonomy_scripting_asset_vo.py
# modules/shared/src/scripting/taxonomy_scripting_config_vo.py
# modules/shared/src/scripting/taxonomy_scripting_document_vo.py
# modules/shared/src/scripting/taxonomy_scripting_psd_vo.py
# modules/shared/src/scripting/taxonomy_scripting_shared_vo.py
# modules/shared/src/scripting/taxonomy_scripting_temperament_vo.py
# modules/shared/src/scripting/taxonomy_scripting_vo.py
```

Delete line 3 + trailing blank line in each.

- [ ] **Step 5: Remove `from __future__ import annotations` from compositor/ files**

```bash
# modules/shared/src/compositor/taxonomy_compositor_layer_vo.py
# modules/shared/src/compositor/taxonomy_compositor_ui_vo.py
# modules/shared/src/compositor/taxonomy_compositor_visual_vo.py
```

Delete line 3 + trailing blank line in each.

- [ ] **Step 6: Remove `from __future__ import annotations` from mcp/ files**

```bash
# modules/shared/src/mcp/taxonomy_mcp_surface_vo.py
# modules/shared/src/mcp/taxonomy_mcp_vo.py
```

Delete line 3 + trailing blank line in each.

- [ ] **Step 7: Remove `from __future__ import annotations` from system/ files**

```bash
# modules/shared/src/system/taxonomy_system_config_vo.py
```

Delete line 3 + trailing blank line.

- [ ] **Step 8: Commit**

```bash
git add modules/shared/src/
git commit -m "refactor: remove 'from __future__ import annotations' from 19 VO files (AES203/AES204)"
```

---

### Task 2: Replace `Any` with `object` in buffer VOs and other VOs

**Covers:** AES304 (bypass comment — `Any` flagged as forbidden token)

**Files:**
- Modify: `common/taxonomy_common_vo.py` (7 buffer VOs + `ResultBox` + `HUDComponent`)
- Modify: `compositor/taxonomy_compositor_ui_vo.py` (`OverlayContent.data`)
- Modify: `compositor/taxonomy_compositor_visual_vo.py` (no `Any` usage — check)
- Modify: `scripting/taxonomy_scripting_psd_vo.py` (unused `Any` import — handled in Task 4)
- Modify: `scripting/taxonomy_scripting_vo.py` (`DesignNarrative` fields)
- Modify: `scripting/taxonomy_scripting_asset_vo.py` (`AssetMetadata` + `AssetContext`)
- Modify: `scripting/taxonomy_scripting_document_vo.py` (`Uuid.__init__`, `BaseValueObject.__eq__`, `PersistentIdentity`)
- Modify: `system/taxonomy_system_config_vo.py` (`SystemConfig` fields)
- Modify: `mcp/taxonomy_mcp_vo.py` (`MCPToolRequestVO.arguments`, `MCPToolResponseVO.content`, `MCPPromptContextVO.arguments`)
- Modify: `mcp/taxonomy_mcp_surface_vo.py` (`PaginatedResponse.items`, `JobResponse.metrics`, `WebSocketMessage.data`)

**Safety:** All 7 buffer VOs (`ImageBufferVO`, `ArrayBufferVO`, `VideoWriterVO`, `FrameBufferVO`, `OverlayBufferVO`, `CallbackVO`, `ShapeTupleVO`) have 0 importers in the repo — `Any`→`object` is zero-risk. Other `Any` usages are in dataclass fields where `object` is equally valid.

- [ ] **Step 1: Fix `taxonomy_common_vo.py` — replace `Any` with `object`**

In `modules/shared/src/common/taxonomy_common_vo.py`:

1. Remove `Any` from the `from typing import Any, Optional` line → `from typing import Optional`
2. Line 58: `value: Any = None` → `value: object = None`
3. Line 62: `def success(cls, value: Any = None)` → `def success(cls, value: object = None)`
4. Line 436: `overlay: Any = None` → `overlay: object = None`
5. Line 437: `static_hud: Any = None` → `static_hud: object = None`
6. Line 464: `data: Any = None` → `data: object = None` (ImageBufferVO)
7. Line 471: `data: Any = None` → `data: object = None` (ArrayBufferVO)
8. Line 478: `handle: Any = None` → `handle: object = None` (VideoWriterVO)
9. Line 485: `data: Any = None` → `data: object = None` (FrameBufferVO)
10. Line 492: `data: Any = None` → `data: object = None` (OverlayBufferVO)
11. Line 499: `handler: Any = None` → `handler: object = None` (CallbackVO)

- [ ] **Step 2: Fix `taxonomy_scripting_vo.py` — replace `Any` with `object`**

In `modules/shared/src/scripting/taxonomy_scripting_vo.py`:

1. Remove `Any` from `from typing import Any, Dict, List, Optional` → `from typing import Dict, List, Optional`
2. Line 130: `details: Dict[str, Any]` → `details: Dict[str, object]`
3. Line 145: `acts: List[Dict[str, Any]]` → `acts: List[Dict[str, object]]`
4. Line 152: `focus_points: List[Any]` → `focus_points: List[object]`
5. Line 153: `beats: List[Any]` → `beats: List[object]`

- [ ] **Step 3: Fix `taxonomy_scripting_asset_vo.py` — replace `Any` with `object`**

In `modules/shared/src/scripting/taxonomy_scripting_asset_vo.py`:

1. Remove `Any` from `from typing import Any, Dict, List` → `from typing import Dict, List`
2. Line 27: `created_at: Any` → `created_at: object`
3. Line 28: `modified_at: Any` → `modified_at: object`
4. Line 37: `structure: Dict[str, Any]` → `structure: Dict[str, object]`

- [ ] **Step 4: Fix `taxonomy_scripting_document_vo.py` — replace `Any` with `object`**

In `modules/shared/src/scripting/taxonomy_scripting_document_vo.py`:

1. Remove `Any` from `from typing import Any, Dict, Optional, Tuple, Type` → `from typing import Dict, Optional, Tuple, Type`
2. Line 24: `def __init__(self, value: Any = None):` → `def __init__(self, value: object = None):`
3. Line 271: `def __eq__(self, other: Any) -> bool:` → `def __eq__(self, other: object) -> bool:`

- [ ] **Step 5: Fix `taxonomy_system_config_vo.py` — replace `Any` with `object`**

In `modules/shared/src/system/taxonomy_system_config_vo.py`:

1. Remove `Any` from `from typing import Any, Dict, List, Optional` → `from typing import Dict, List, Optional`
2. Line 18: `video: Any = None` → `video: object = None`
3. Line 19: `parsing: Any = None` → `parsing: object = None`
4. Line 20: `rendering: Any = None` → `rendering: object = None`
5. Line 220: `def to_dict(self) -> Dict[str, Any]:` → `def to_dict(self) -> Dict[str, object]:`

- [ ] **Step 6: Fix `taxonomy_mcp_vo.py` — replace `Any` with `object`**

In `modules/shared/src/mcp/taxonomy_mcp_vo.py`:

1. Remove `Any` from `from typing import Any` → delete the entire `from typing import Any` line
2. Line 12: `arguments: dict[str, Any]` → `arguments: dict[str, object]`
3. Line 18: `content: dict[str, Any]` → `content: dict[str, object]`
4. Line 33: `arguments: dict[str, Any]` → `arguments: dict[str, object]`

- [ ] **Step 7: Fix `taxonomy_mcp_surface_vo.py` — replace `Any` with `object`**

In `modules/shared/src/mcp/taxonomy_mcp_surface_vo.py`:

1. Remove `Any` from `from typing import Any, Dict, List, Optional` → `from typing import Dict, List, Optional`
2. Line 91: `items: List[Dict[str, Any]]` → `items: List[Dict[str, object]]`
3. Line 155: `metrics: Optional[Dict[str, Any]]` → `metrics: Optional[Dict[str, object]]`
4. Line 198: `data: Dict[str, Any]` → `data: Dict[str, object]`
5. Line 204: `def to_json(self) -> Dict[str, Any]:` → `def to_json(self) -> Dict[str, object]:`

- [ ] **Step 8: Fix `taxonomy_compositor_ui_vo.py` — replace `Any` with `object`**

In `modules/shared/src/compositor/taxonomy_compositor_ui_vo.py`:

1. Remove `Any` from `from typing import Any, Dict, Optional, Tuple` → `from typing import Dict, Optional, Tuple`
2. Line 155: `data: Dict[str, Any]` → `data: Dict[str, object]`

- [ ] **Step 9: Commit**

```bash
git add modules/shared/src/
git commit -m "refactor: replace 'Any' with 'object' in VO dataclass fields (AES304)"
```

---

### Task 3: Fix empty class bodies — convert to type aliases or delete orphans

**Covers:** AES303 (dead/empty class), AES304 (`pass` flagged as bypass token)

**Files:**
- Modify: `scripting/taxonomy_scripting_document_vo.py` (WorldId, LayerId)
- Modify: `common/taxonomy_common_vo.py` (VisualOverlay — delete)

**Safety:** `WorldId`/`LayerId` used only as constructor calls (`WorldId("w1")`), never `isinstance`. Type alias preserves behavior. `VisualOverlay` has 0 importers — delete is safe.

- [ ] **Step 1: Convert `WorldId` and `LayerId` to type aliases**

In `modules/shared/src/scripting/taxonomy_scripting_document_vo.py`:

Replace lines 36-43:
```python
@dataclass(frozen=True)
class WorldId(Uuid):
    pass


@dataclass(frozen=True)
class LayerId(Uuid):
    pass
```

With:
```python
WorldId = Uuid
LayerId = Uuid
```

- [ ] **Step 2: Delete orphan `VisualOverlay` class**

In `modules/shared/src/common/taxonomy_common_vo.py`:

Delete lines 442-444:
```python
@dataclass(frozen=True)
class VisualOverlay:
    pass
```

- [ ] **Step 3: Commit**

```bash
git add modules/shared/src/
git commit -m "refactor: convert empty classes to type aliases, delete orphan VisualOverlay (AES303)"
```

---

### Task 4: Fix unused imports (F401 + AES204)

**Covers:** F401 (unused imports), AES204 (bad import intent)

**Files:**
- Modify: `scripting/taxonomy_scripting_analysis_vo.py`
- Modify: `scripting/taxonomy_scripting_psd_vo.py`
- Modify: `scripting/taxonomy_scripting_shared_vo.py`

- [ ] **Step 1: Fix `taxonomy_scripting_analysis_vo.py`**

In `modules/shared/src/scripting/taxonomy_scripting_analysis_vo.py`:

Replace lines 6-10:
```python
from modules.shared.src.scripting.taxonomy_scripting_shared_vo import Bounds, Layer
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    MIN_LAYER_DURATION,
    MAX_LAYER_DURATION,
)
```

With:
```python
from modules.shared.src.scripting.taxonomy_scripting_shared_vo import Layer
```

(`Bounds` is unused — `ClassifiedLayer` uses `Layer` not `Bounds`. `MIN_LAYER_DURATION`/`MAX_LAYER_DURATION` are unused.)

- [ ] **Step 2: Fix `taxonomy_scripting_psd_vo.py`**

In `modules/shared/src/scripting/taxonomy_scripting_psd_vo.py`:

Replace line 11:
```python
from typing import Any, List, Optional, Tuple
```

With:
```python
from typing import List, Optional
```

(`Any`, `Tuple` unused — all fields use concrete types. `Optional` is used by `LayerVisibility.opacity_override` equivalent, check... actually `Optional` is not used in this file. Let me verify — `BackgroundLayerIdsVO` doesn't use Optional. `ParseOptionsVO` doesn't either. Remove `Optional` too.)

Actually, let me re-check: scanning the file, `Optional` is not used anywhere in `taxonomy_scripting_psd_vo.py`. So:

```python
from typing import List
```

Wait — `List` is used by `BackgroundLayerIdsVO.from_list`. So keep `List`, remove `Any`, `Optional`, `Tuple`.

- [ ] **Step 3: Fix `taxonomy_scripting_shared_vo.py`**

In `modules/shared/src/scripting/taxonomy_scripting_shared_vo.py`:

Replace lines 6-10:
```python
from modules.shared.src.common.taxonomy_common_vo import (
    Uuid,
    LayerId,
    PixelDimension,
)
```

With:
```python
from modules.shared.src.common.taxonomy_common_vo import LayerId
```

(`Uuid` unused in this file — `Layer.id` uses `Optional[LayerId]` not `Uuid`. `PixelDimension` unused.)

- [ ] **Step 4: Commit**

```bash
git add modules/shared/src/
git commit -m "refactor: remove unused imports from scripting VOs (F401/AES204)"
```

---

### Task 5: Fix F821 undefined name + verify all 19 files pass lint

**Covers:** F821 (undefined name `AlgorithmicTemperament`), verification

**Files:**
- Modify: `scripting/taxonomy_scripting_vo.py`
- Verify: all 19 VO files

- [ ] **Step 1: Fix `taxonomy_scripting_vo.py` — import `AlgorithmicTemperament` at top**

In `modules/shared/src/scripting/taxonomy_scripting_vo.py`:

Add after the existing imports (after line 7 `from typing import Dict, List, Optional`):
```python
from ..scripting.taxonomy_scripting_temperament_vo import AlgorithmicTemperament
```

Wait — this file IS in the scripting directory. The import should be:
```python
from .taxonomy_scripting_temperament_vo import AlgorithmicTemperament
```

Also, the lazy import in `__post_init__` (lines 157-159) can be removed since we now have a top-level import. But keeping it is harmless (re-import is a no-op). For minimal change, just add the top-level import and leave `__post_init__` as-is.

Actually, since we removed `from __future__ import annotations` in Task 1, the string annotation `"AlgorithmicTemperament"` at line 151 is now evaluated at class body time. With the top-level import, this will resolve correctly.

- [ ] **Step 2: Verify all 19 VO files pass lint**

```bash
cd /home/raka/Projects/psd-timelapse
~/.cargo/bin/lint-arwaky-cli scan modules/shared --format json > /tmp/lint_after.json
python3 -c "
import json
d = json.load(open('/tmp/lint_after.json'))
vo = [f for f in d if 'taxonomy' in f['file']['value'] and f['file']['value'].endswith('_vo.py')]
print('VO findings remaining:', len(vo))
if vo:
    for f in vo:
        print(f'  {f}')
"
```

Expected: `VO findings remaining: 0`

- [ ] **Step 3: Run existing tests**

```bash
cd /home/raka/Projects/psd-timelapse/modules/scripting && pytest
cd /home/raka/Projects/psd-timelapse && pytest
```

Expected: All tests pass. `WorldId`/`LayerId` type aliases work identically to subclasses for constructor calls.

- [ ] **Step 4: Commit**

```bash
git add modules/shared/src/
git commit -m "refactor: fix F821 undefined name, verify 0 VO lint findings (Issue #12)"
```

---

### Task 6: Final verification and acceptance

**Covers:** Acceptance criteria validation

- [ ] **Step 1: Run full lint scan and confirm 0 VO findings**

```bash
cd /home/raka/Projects/psd-timelapse
~/.cargo/bin/lint-arwaky-cli scan modules/shared --format json > /tmp/lint_final.json
python3 -c "
import json
d = json.load(open('/tmp/lint_final.json'))
vo = [f for f in d if 'taxonomy' in f['file']['value'] and f['file']['value'].endswith('_vo.py')]
print(f'Total findings: {len(d)}')
print(f'VO findings: {len(vo)}')
assert len(vo) == 0, f'Expected 0 VO findings, got {len(vo)}'
print('ACCEPTANCE: PASS — 0 VO findings')
"
```

- [ ] **Step 2: Verify WorldId/LayerId still constructable**

```bash
cd /home/raka/Projects/psd-timelapse
python3 -c "
from modules.shared.src.scripting.taxonomy_scripting_document_vo import WorldId, LayerId
w = WorldId('w1')
l = LayerId('l1')
print(f'WorldId(\"w1\") = {w}')
print(f'LayerId(\"l1\") = {l}')
assert str(w) == 'w1'
assert str(l) == 'l1'
print('WorldId/LayerId type aliases: PASS')
"
```

- [ ] **Step 3: Verify no `Any`, no `pass`, no `from __future__` remain in VO files**

```bash
cd /home/raka/Projects/psd-timelapse
python3 -c "
import glob, re
vo_files = glob.glob('modules/shared/src/**/taxonomy_*_vo.py', recursive=True)
issues = []
for f in vo_files:
    content = open(f).read()
    if 'from __future__ import annotations' in content:
        issues.append(f'{f}: still has __future__ import')
    if re.search(r': Any\b', content):
        issues.append(f'{f}: still has Any type annotation')
    if re.search(r'class \w+.*:\s*\n\s*pass\b', content):
        issues.append(f'{f}: still has empty class with pass')
if issues:
    for i in issues:
        print(f'FAIL: {i}')
else:
    print('ACCEPTANCE: PASS — no Any, no pass, no __future__ in VO files')
"
```

- [ ] **Step 4: Verify config unchanged**

```bash
cd /home/raka/Projects/psd-timelapse
git diff lint_arwaky.config.python.yaml
# Should show no changes
```

- [ ] **Step 5: Mark Issue #12 complete**

```bash
gh issue close 12 --comment "Refactored 19 taxonomy*_vo.py files to 0 lint findings. Changes: removed 'from __future__ import annotations' (23 AES203 + 22 AES204), replaced Any→object (7 buffer VOs + 12 other), converted empty classes to type aliases (WorldId, LayerId), deleted orphan VisualOverlay, removed unused imports (F401), fixed F821 undefined name. Config unchanged."
```
