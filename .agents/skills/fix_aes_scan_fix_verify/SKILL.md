---
name: "fix_aes_scan_fix_verify"
description: "Run lint-arwaky scan, identify violations, apply fixes, and verify — the complete scan-fix-verify cycle for AES compliance."
---

# Scan → Fix → Verify Cycle

This skill packages the repeated workflow of scanning modules for AES violations, identifying fixable patterns, applying fixes, and verifying compliance.

## When to Use

- User wants to check a module's AES compliance
- User reports "fix violations in X" or "scan module Y"
- After creating new files that need contract wiring

---

## The Three-Phase Workflow

### Phase 1 — Scan

```bash
lint-arwaky-cli scan modules/<module_name>/src/
```

**Expected output format:**
```
── [python] scripting — 0 violations ──
   (clean)

── [python] compositor — 856 violations ──
       AES202: 338
       AES304: 299
       ...
```

**Interpretation:**
- `0 violations` → module is compliant, no action needed
- `>0 violations` → categorize by severity and group

| Group | Violations | Priority |
|-------|-----------|----------|
| CRITICAL | AES304 (bypass comments) | Fix first — security risk |
| HIGH | AES201 (forbidden import), AES202 (missing mandatory), AES403/404 (role violations) | Fix second |
| MEDIUM | AES203 (unused), AES204 (dummy), AES405/406 | Fix third |
| LOW | AES102 (naming), AES301/302 (file limits) | Fix last |

### Phase 2 — Categorize Violations

After scan, categorize violations into fixable patterns:

| Pattern | Violation Codes | Fix Skill | Action |
|---------|----------------|-----------|--------|
| **Missing contract** | AES202 + AES403 (capability), AES202 + AES404 (infra) | `fix_aes202_aes403_aes404_contract_creation` | Create protocol/port in shared, wire inheritance |
| **Agent missing DI** | AES201 + AES405 | `fix_aes201_aes405_dependency_inversion_agent` | Add aggregate contract, inject via constructor |
| **Surface import violation** | AES201 (surface imports infra/capability) | `fix_aes201_surface_import_enforcement` | Use aggregate facade instead of concrete imports |
| **Bypass comments** | AES304 | `fix_aes304_bypass_comments` | Replace unwrap/try/expect with proper error handling |
| **Naming violations** | AES101, AES102 | `fix_aes101_aes102_naming_compliance` | Rename files to prefix_concept_suffix pattern |
| **Cross-capability import** | AES201 (capability→capability) | `fix_aes201_capability_cross_import` | Extract shared protocol in contract layer |

### Phase 3 — Apply Fixes

For each violation category, apply the corresponding skill:

```bash
# Example: Fix missing contracts in scripting module
# Step 1: Identify files without contract imports
python3 << 'EOF'
import pathlib, ast

scripting = pathlib.Path("modules/scripting/src")
for fpath in sorted(scripting.glob("*.py")):
    if fpath.name.startswith("__"):
        continue
    
    src = fpath.read_text()
    tree = ast.parse(src)
    
    # Check imports for contract pattern
    has_contract = False
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom):
            if "_protocol" in str(n.module) or "_port" in str(n.module) or "_aggregate" in str(n.module):
                has_contract = True
                break
    
    if not has_contract:
        print(f"MISSING CONTRACT: {fpath.name}")
EOF

# Step 2: Create missing contracts (use fix_aes202_aes403_aes404_contract_creation skill)
# Step 3: Wire inheritance in each file
```

### Phase 4 — Verify

After applying fixes, re-run the scan:

```bash
lint-arwaky-cli scan modules/<module_name>/src/
```

**Success criteria:**
- `0 violations` or only LOW-priority violations remaining
- No CRITICAL (AES304) violations
- No HIGH (AES201, AES202, AES403, AES404) violations

---

## Quick Commands

### Scan all modules
```bash
lint-arwaky-cli scan modules/
```

### Filter by violation code
```bash
lint-arwaky-cli scan modules/ --filter AES403  # Only capability protocol violations
lint-arwaky-cli scan modules/ --filter AES304  # Only bypass comments
```

### Check specific module
```bash
lint-arwaky-cli scan modules/scripting/src/
```

---

## DTO Migration Pattern

When scanning, you may find DTOs defined in infrastructure layer. This is a violation of the taxonomy separation principle.

**Fix pattern:**
1. Create `modules/shared/src/<feature>/taxonomy_<feature>_<concept>_vo.py`
2. Move DTO class from infrastructure to taxonomy (rename to `*VO`)
3. Update infrastructure imports: `from modules.shared.src.<feature>.taxonomy_<feature>_<concept>_vo import *VO`
4. Delete local DTO class from infrastructure file

**Example:**
```python
# BEFORE (infrastructure_psdtools_adapter.py)
class PsdLayerDTO: ...  # DTO in wrong layer

# AFTER (taxonomy_scripting_layer_vo.py)
class PsdLayerDataVO: ...  # Data VO in taxonomy

# infrastructure imports from taxonomy
from modules.shared.src.scripting.taxonomy_scripting_layer_vo import PsdLayerDataVO
```

---

## Real Examples from This Session

| Module | Violations | Pattern | Fix Applied |
|--------|-----------|---------|-------------|
| scripting | 0 | Clean | Already compliant — contracts properly wired |
| compositor | 856 | Missing contracts + bypass comments | Need `fix_aes202_aes403_aes404_contract_creation` + `fix_aes304_bypass_comments` |
| rendering | 764 | Missing contracts + bypass comments | Same as compositor |
| system | 1267 | Massive violations — needs full scan-fix-verify cycle | Priority: AES202 → AES304 → AES201 → others |
