# Scripting Taxonomy + Contract Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use compose:subagent (recommended) or compose:execute to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Align and complete the scripting taxonomy and contract layers in the shared workspace so capabilities/infrastructure can be implemented on a stable, FRD-correct foundation.

**Architecture:** Complete shared taxonomy VOs/constants/events/errors first, then define contract protocols/aggregate with VO-only signatures, keeping all imports bottom-up per AES201.

**Tech Stack:** Python 3.9+, dataclasses, enum, typing. No external runtime dependencies for taxonomy/contract.

## Global Constraints

- All taxonomy/contract files live under `modules/shared/src/scripting/` and `modules/shared/src/common/`.
- Naming: `taxonomy_*` and `contract_*` prefixes only; suffixes follow AES102 strict/flexible rules.
- Imports: taxonomy imports taxonomy only; contract imports taxonomy + contract only.
- No primitives in contract signatures (AES402); use VO/constant types.
- Full FRD scope, TDD required, module-library-first, feature worktree at `.worktrees/feat/scripting`.

---

### Task 1: Align shared constants and fix mismatched types

**Covers:** FRD §2.3, §6.1, §6.2

**Files:**
- Modify: `modules/shared/src/scripting/taxonomy_scripting_constant.py`
- Test: `modules/shared/tests/test_taxonomy_scripting_constant.py`

**Interfaces:**
- Consumes: None
- Produces: Exact constants used by all later tasks.

- [ ] **Step 1: Write the failing test**

```python
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    BRUSH_DURATION,
    DRAG_DURATION,
    FADE_DURATION,
    INSTANT_DURATION,
    DEFAULT_FPS,
    MIN_LAYER_DURATION,
    MAX_LAYER_DURATION,
    LAYER_CATEGORIES,
    NARRATIVE_ARCS,
    TEMPERAMENT_STYLES,
)

def test_required_constants_exist():
    assert BRUSH_DURATION > 0
    assert DRAG_DURATION > 0
    assert FADE_DURATION > 0
    assert INSTANT_DURATION >= 0
    assert DEFAULT_FPS == 24.0
    assert MIN_LAYER_DURATION > 0
    assert MAX_LAYER_DURATION > MIN_LAYER_DURATION

def test_layer_categories_are_complete():
    required = {"BACKGROUND", "SUBJECT", "OVERLAY", "TEXT", "SKETCH"}
    assert required.issubset(set(LAYER_CATEGORIES))

def test_narrative_arcs_are_complete():
    required = {"BUILDUP", "CLIMAX", "RESOLUTION"}
    assert required.issubset(set(NARRATIVE_ARCS))

def test_temperament_styles_include_deliberate():
    assert "DELIBERATE" in TEMPERAMENT_STYLES
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest modules/shared/tests/test_taxonomy_scripting_constant.py -v`
Expected: FAIL with missing imports/attributes

- [ ] **Step 3: Write minimal implementation**

```python
BRUSH_DURATION = 2.5
DRAG_DURATION = 3.0
FADE_DURATION = 2.0
INSTANT_DURATION = 0.5
DEFAULT_FPS = 24.0
MIN_LAYER_DURATION = 0.5
MAX_LAYER_DURATION = 6.0
LAYER_CATEGORIES = ("BACKGROUND", "SUBJECT", "OVERLAY", "TEXT", "SKETCH")
NARRATIVE_ARCS = ("BUILDUP", "CLIMAX", "RESOLUTION")
TEMPERAMENT_STYLES = ("CAUTIOUS", "DELIBERATE", "CONFIDENT", "RAPID")

__all__ = [
    "BRUSH_DURATION",
    "DRAG_DURATION",
    "FADE_DURATION",
    "INSTANT_DURATION",
    "DEFAULT_FPS",
    "MIN_LAYER_DURATION",
    "MAX_LAYER_DURATION",
    "LAYER_CATEGORIES",
    "NARRATIVE_ARCS",
    "TEMPERAMENT_STYLES",
]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest modules/shared/tests/test_taxonomy_scripting_constant.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/shared/src/scripting/taxonomy_scripting_constant.py modules/shared/tests/test_taxonomy_scripting_constant.py
git commit -m "feat: align scripting constants to FRD"
```

---

### Task 2: Add missing FRD shared value objects

**Covers:** FRD §2.1

**Files:**
- Create: `modules/shared/src/scripting/taxonomy_scripting_shared_vo.py`
- Test: `modules/shared/tests/test_taxonomy_scripting_shared_vo.py`

**Interfaces:**
- Consumes: `modules/shared/src/common/taxonomy_common_vo.py`
- Produces: `Bounds`, `Layer`, `Document`, `TimelineAction`, `Timeline`

- [ ] **Step 1: Write the failing test**

```python
from modules.shared.src.scripting.taxonomy_scripting_shared_vo import (
    Bounds,
    Layer,
    Document,
    TimelineAction,
    Timeline,
)

def test_bounds_area():
    b = Bounds(x=0, y=0, width=10, height=20)
    assert b.area == 200

def test_layer_defaults():
    layer = Layer(name="L1")
    assert layer.id is not None
    assert layer.bounds is not None

def test_document_valid_when_layers_present():
    doc = Document(canvas_width=1920, canvas_height=1080, layers=[Layer(name="L1")])
    assert doc.is_valid is True

def test_timeline_action_duration_non_negative():
    action = TimelineAction(layer_id="L1", start_time=0.0, duration=1.0, reveal_style="brush")
    assert action.duration >= 0.0

def test_timeline_total_duration_from_actions():
    tl = Timeline(fps=24.0, actions=[TimelineAction(layer_id="L1", start_time=0.0, duration=1.0, reveal_style="brush")])
    assert tl.total_duration >= 1.0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest modules/shared/tests/test_taxonomy_scripting_shared_vo.py -v`
Expected: FAIL with import error

- [ ] **Step 3: Write minimal implementation**

```python
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from modules.shared.src.common.taxonomy_common_vo import (
    Uuid,
    LayerId,
    PixelDimension,
)


@dataclass(frozen=True)
class Bounds:
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0

    @property
    def area(self) -> float:
        return float(self.width * self.height)


@dataclass(frozen=True)
class Layer:
    id: Optional[LayerId] = field(default=None)
    name: str = "Layer"
    bounds: Bounds = field(default_factory=Bounds)
    opacity: float = 1.0
    visibility: bool = True
    z_index: int = 0


@dataclass(frozen=True)
class Document:
    canvas_width: int = 1920
    canvas_height: int = 1080
    layers: List[Layer] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return self.canvas_width > 0 and self.canvas_height > 0 and len(self.layers) > 0


@dataclass(frozen=True)
class TimelineAction:
    layer_id: str = ""
    start_time: float = 0.0
    duration: float = 0.0
    reveal_style: str = "fade"


@dataclass(frozen=True)
class Timeline:
    fps: float = 24.0
    actions: List[TimelineAction] = field(default_factory=list)

    @property
    def total_duration(self) -> float:
        if not self.actions:
            return 0.0
        return max((a.start_time + a.duration for a in self.actions), default=0.0)


__all__ = ["Bounds", "Layer", "Document", "TimelineAction", "Timeline"]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest modules/shared/tests/test_taxonomy_scripting_shared_vo.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/shared/src/scripting/taxonomy_scripting_shared_vo.py modules/shared/tests/test_taxonomy_scripting_shared_vo.py
git commit -m "feat: add shared scripting VOs per FRD"
```

---

### Task 3: Add missing feature-specific taxonomy types

**Covers:** FRD §2.2

**Files:**
- Create: `modules/shared/src/scripting/taxonomy_scripting_analysis_vo.py`
- Test: `modules/shared/tests/test_taxonomy_scripting_analysis_vo.py`

**Interfaces:**
- Consumes: `taxonomy_scripting_shared_vo`, `taxonomy_scripting_constant`, `taxonomy_scripting_temperament_vo`
- Produces: `ComplexityMetrics`, `ComplexityScore`, `ClassifiedLayer`, `EmotionalBeat`, `CameraKeyframe`, `CameraPlan`

- [ ] **Step 1: Write the failing test**

```python
from modules.shared.src.scripting.taxonomy_scripting_analysis_vo import (
    ComplexityMetrics,
    ComplexityScore,
    ClassifiedLayer,
    EmotionalBeat,
    CameraKeyframe,
    CameraPlan,
)

def test_complexity_score_between_zero_and_one():
    score = ComplexityScore(value=0.5, metrics=ComplexityMetrics(pixel_count=100, bound_area=10.0, child_count=0, mask_entropy=0.0))
    assert 0.0 <= score.value <= 1.0

def test_classified_layer_has_category():
    cl = ClassifiedLayer(layer=None, category="BACKGROUND", complexity=ComplexityScore(value=0.1, metrics=ComplexityMetrics(pixel_count=10, bound_area=1.0, child_count=0, mask_entropy=0.0)))
    assert cl.category == "BACKGROUND"

def test_camera_plan_minimum_two_keyframes():
    plan = CameraPlan(keyframes=[CameraKeyframe(frame=0, x=0.0, y=0.0, zoom=1.0), CameraKeyframe(frame=24, x=10.0, y=10.0, zoom=1.5)])
    assert len(plan.keyframes) >= 2
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest modules/shared/tests/test_taxonomy_scripting_analysis_vo.py -v`
Expected: FAIL with import error

- [ ] **Step 3: Write minimal implementation**

```python
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from modules.shared.src.scripting.taxonomy_scripting_shared_vo import Bounds, Layer
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    MIN_LAYER_DURATION,
    MAX_LAYER_DURATION,
)


@dataclass(frozen=True)
class ComplexityMetrics:
    pixel_count: int = 0
    bound_area: float = 0.0
    child_count: int = 0
    mask_entropy: float = 0.0


@dataclass(frozen=True)
class ComplexityScore:
    value: float = 0.0
    metrics: ComplexityMetrics = field(default_factory=ComplexityMetrics)

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, min(1.0, self.value)))


@dataclass(frozen=True)
class ClassifiedLayer:
    layer: Layer
    category: str = ""
    complexity: ComplexityScore = field(default_factory=lambda: ComplexityScore())


@dataclass(frozen=True)
class EmotionalBeat:
    timing_offset: float = 0.0
    intensity: float = 0.5


@dataclass(frozen=True)
class CameraKeyframe:
    frame: int = 0
    x: float = 0.0
    y: float = 0.0
    zoom: float = 1.0
    easing: str = "ease_in_out"


@dataclass(frozen=True)
class CameraPlan:
    keyframes: List[CameraKeyframe] = field(default_factory=list)
    transition_type: str = "smooth"


__all__ = [
    "ComplexityMetrics",
    "ComplexityScore",
    "ClassifiedLayer",
    "EmotionalBeat",
    "CameraKeyframe",
    "CameraPlan",
]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest modules/shared/tests/test_taxonomy_scripting_analysis_vo.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/shared/src/scripting/taxonomy_scripting_analysis_vo.py modules/shared/tests/test_taxonomy_scripting_analysis_vo.py
git commit -m "feat: add scripting analysis taxonomy VOs"
```

---

### Task 4: Fix narrative and temperament taxonomy shapes to FRD

**Covers:** FRD §2.2

**Files:**
- Modify: `modules/shared/src/scripting/taxonomy_scripting_vo.py`
- Modify: `modules/shared/src/scripting/taxonomy_scripting_temperament_vo.py`
- Test: `modules/shared/tests/test_taxonomy_scripting_narrative_temperament.py`

**Interfaces:**
- Consumes: existing taxonomy files
- Produces: `DesignNarrative` with `arc`, `temperament`, `focus_points`, `beats`; `AlgorithmicTemperament` with `speed_multiplier`, `variance_tolerance`

- [ ] **Step 1: Write the failing test**

```python
from modules.shared.src.scripting.taxonomy_scripting_vo import DesignNarrative
from modules.shared.src.scripting.taxonomy_scripting_temperament_vo import AlgorithmicTemperament

def test_design_narrative_has_frd_fields():
    narrative = DesignNarrative(
        title="Test",
        arc="BUILDUP",
        temperament=AlgorithmicTemperament(speed_multiplier=1.2, variance_tolerance=0.3),
        focus_points=[],
        beats=[],
    )
    assert narrative.arc == "BUILDUP"
    assert narrative.tempo_multiplier == 1.2

def test_temperament_exposes_frd_fields():
    t = AlgorithmicTemperament(speed_multiplier=0.8, variance_tolerance=0.2)
    assert t.speed_multiplier == 0.8
    assert t.variance_tolerance == 0.2
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest modules/shared/tests/test_taxonomy_scripting_narrative_temperament.py -v`
Expected: FAIL with missing fields

- [ ] **Step 3: Write minimal implementation**

Update `taxonomy_scripting_vo.py` `DesignNarrative` to include:
- `arc: str = "BUILDUP"`
- `temperament: AlgorithmicTemperament = field(default_factory=AlgorithmicTemperament)`
- `focus_points: List[Any] = field(default_factory=list)`
- `beats: List[Any] = field(default_factory=list)`
- keep backward-compatible aliases if needed

Update `taxonomy_scripting_temperament_vo.py` `AlgorithmicTemperament` to include:
- `speed_multiplier: float = 1.0`
- `variance_tolerance: float = 0.2`
- derive existing behavior from these fields or keep existing fields plus FRD fields

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest modules/shared/tests/test_taxonomy_scripting_narrative_temperament.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/shared/src/scripting/taxonomy_scripting_vo.py modules/shared/src/scripting/taxonomy_scripting_temperament_vo.py modules/shared/tests/test_taxonomy_scripting_narrative_temperament.py
git commit -m "fix: align narrative/temperament VOs to FRD"
```

---

### Task 5: Add missing scripting error/event taxonomy

**Covers:** FRD §2.2, §8

**Files:**
- Modify: `modules/shared/src/scripting/taxonomy_scripting_error.py`
- Modify: `modules/shared/src/scripting/taxonomy_scripting_event.py`
- Test: `modules/shared/tests/test_taxonomy_scripting_errors_events.py`

**Interfaces:**
- Consumes: existing base error/event types
- Produces: Complete scripting error/event set for downstream use

- [ ] **Step 1: Write the failing test**

```python
from modules.shared.src.scripting.taxonomy_scripting_error import (
    ScriptingError,
    PsdNotFoundError,
    PsdParseError,
    LayerClassificationError,
    TimelinePlanningError,
    ValidationError,
    ProjectKeyError,
    ManifestGenerationError,
)
from modules.shared.src.scripting.taxonomy_scripting_event import (
    PSDParsedEvent,
    LayerAnalyzedEvent,
    TimelineGeneratedEvent,
    ScriptingFailedEvent,
)

def test_psd_not_found_error_creation():
    err = PsdNotFoundError.create(file_path=None)
    assert "not found" in str(err).lower()

def test_scripting_failed_event_payload():
    event = ScriptingFailedEvent(job_id=None, error_code=None, error_message=None, phase=None)
    payload = event.to_payload()
    assert payload is not None
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest modules/shared/tests/test_taxonomy_scripting_errors_events.py -v`
Expected: FAIL from missing imports/types

- [ ] **Step 3: Write minimal implementation**

Ensure:
- `taxonomy_scripting_error.py` exports all required FRD errors and factory methods.
- `taxonomy_scripting_event.py` exports all required FRD events with `to_payload()` implementations using existing base event helpers.
- Remove undefined cross-imports or replace with available types.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest modules/shared/tests/test_taxonomy_scripting_errors_events.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/shared/src/scripting/taxonomy_scripting_error.py modules/shared/src/scripting/taxonomy_scripting_event.py modules/shared/tests/test_taxonomy_scripting_errors_events.py
git commit -m "feat: complete scripting error/event taxonomy"
```

---

### Task 6: Define scripting contract protocols and aggregate

**Cores:** FRD §3

**Files:**
- Create: `modules/shared/src/scripting/contract_layer_analyzer_protocol.py`
- Create: `modules/shared/src/scripting/contract_layer_classifier_protocol.py`
- Create: `modules/shared/src/scripting/contract_narrative_resolver_protocol.py`
- Create: `modules/shared/src/scripting/contract_timeline_builder_protocol.py`
- Modify: `modules/shared/src/scripting/contract_scripting_aggregate.py`
- Test: `modules/shared/tests/test_scripting_contracts.py`

**Interfaces:**
- Consumes: completed taxonomy from Tasks 1-5
- Produces: Protocol contracts with VO-only signatures per FRD §3

- [ ] **Step 1: Write the failing test**

```python
from modules.shared.src.scripting.contract_layer_analyzer_protocol import LayerAnalyzerProtocol
from modules.shared.src.scripting.contract_layer_classifier_protocol import LayerClassifierProtocol
from modules.shared.src.scripting.contract_narrative_resolver_protocol import NarrativeResolverProtocol
from modules.shared.src.scripting.contract_timeline_builder_protocol import TimelineBuilderProtocol
from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate

def test_protocols_are_runtime_checkable():
    assert hasattr(LayerAnalyzerProtocol, "__instancecheck__")
    assert hasattr(LayerClassifierProtocol, "__instancecheck__")

def test_aggregate_methods_exist():
    assert hasattr(ScriptingAggregate, "parse_psd")
    assert hasattr(ScriptingAggregate, "classify_layers")
    assert hasattr(ScriptingAggregate, "plan_narrative")
    assert hasattr(ScriptingAggregate, "generate_timeline")
    assert hasattr(ScriptingAggregate, "generate_manifest")
    assert hasattr(ScriptingAggregate, "validate_psd")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest modules/shared/tests/test_scripting_contracts.py -v`
Expected: FAIL with import/signature mismatch

- [ ] **Step 3: Write minimal implementation**

Create/adjust contracts:
- `contract_layer_analyzer_protocol.py`: `analyze(layer: Layer, document: Document) -> ComplexityScore`
- `contract_layer_classifier_protocol.py`: `classify(document: Document) -> List[ClassifiedLayer]`
- `contract_narrative_resolver_protocol.py`: `resolve(classified_layers: List[ClassifiedLayer]) -> DesignNarrative`
- `contract_timeline_builder_protocol.py`: `build(narrative: DesignNarrative, classified_layers: List[ClassifiedLayer]) -> Timeline`
- `contract_scripting_aggregate.py`: exact facade methods matching FRD §3.3 using VO types only

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest modules/shared/tests/test_scripting_contracts.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/shared/src/scripting/contract_*.py modules/shared/tests/test_scripting_contracts.py
git commit -m "feat: define scripting contracts per FRD"
```

---

### Task 7: Finalize shared scripting package exports

**Covers:** FRD §2, §3

**Files:**
- Modify: `modules/shared/src/scripting/__init__.py`
- Test: `modules/shared/tests/test_scripting_shared_exports.py`

**Interfaces:**
- Consumes: Tasks 1-6
- Produces: Single import surface for downstream capabilities/infra

- [ ] **Step 1: Write the failing test**

```python
import modules.shared.src.scripting as scripting

def test_required_taxonomy_exports():
    assert hasattr(scripting, "Bounds")
    assert hasattr(scripting, "Layer")
    assert hasattr(scripting, "Document")
    assert hasattr(scripting, "TimelineAction")
    assert hasattr(scripting, "Timeline")

def test_required_contract_exports():
    assert hasattr(scripting, "ScriptingAggregate")
    assert hasattr(scripting, "LayerAnalyzerProtocol")
    assert hasattr(scripting, "LayerClassifierProtocol")
    assert hasattr(scripting, "NarrativeResolverProtocol")
    assert hasattr(scripting, "TimelineBuilderProtocol")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest modules/shared/tests/test_scripting_shared_exports.py -v`
Expected: FAIL

- [ ] **Step 3: Write minimal implementation**

Update `modules/shared/src/scripting/__init__.py` to export all new taxonomy/contract symbols while preserving existing exports.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest modules/shared/tests/test_scripting_shared_exports.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/shared/src/scripting/__init__.py modules/shared/tests/test_scripting_shared_exports.py
git commit -m "feat: finalize scripting shared exports"
```

---

## Execution Handoff

Plan saved. How would you like to execute it?
- Subagent, always
- Subagent, this time
- Inline, always
- Inline, this time

If no preference is provided, I will continue inline and implement Tasks 1-7 sequentially with TDD.
