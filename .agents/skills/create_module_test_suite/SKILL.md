---
name: "create_module_test_suite"
description: "Create comprehensive test suite for any module: contract tests, unit tests, and integration tests. Use when adding tests to a module."
---

# Module Test Suite Creation Skill

This skill outlines the workflow for creating a complete test suite for any module in the PSD Timelapse project.

## Workflow Overview

```
1. ANALYZE → 2. FIXTURES → 3. CONTRACT → 4. UNIT → 5. INTEGRATION → 6. VERIFY
```

---

## Phase 1: Analyze Module

### Steps

1. **Read module structure**: List all files in `modules/<name>/src/`
2. **Identify layers**:
   - `capabilities_*.py` → Business logic (needs unit tests)
   - `infrastructure_*.py` → I/O adapters (needs integration tests)
   - `agent_*.py` → Orchestrator (needs unit + integration tests)
   - `root_*.py` → DI container (needs integration tests)
3. **Read contracts**: Check `modules/shared/src/<name>/contract_*.py` for protocols
4. **Check existing tests**: What's already tested?

### Output

```markdown
| File | Layer | Protocol | Test Coverage |
|------|-------|----------|---------------|
| capabilities_foo.py | Capabilities | FooProtocol | ❌ None |
| infrastructure_bar.py | Infrastructure | BarPort | ❌ None |
```

---

## Phase 2: Create Fixtures

### File: `tests/conftest.py`

Create reusable fixtures for all test types:

```python
import pytest
from modules.shared.src.<name>.taxonomy_* import *

# ── Entity Fixtures ──
@pytest.fixture
def sample_entity():
    return Entity(id="test_01", name="Test")

# ── Value Object Fixtures ──
@pytest.fixture
def sample_vo():
    return SomeVO(value="test")

# ── Config Fixtures ──
@pytest.fixture
def default_config():
    return ConfigVO(default="value")

# ── Mock Fixtures ──
@pytest.fixture
def mock_adapter():
    return MockAdapter()
```

### Naming Convention

| Fixture | Purpose |
|---------|---------|
| `sample_*` | Basic test data |
| `empty_*` | Empty/zero-state |
| `simple_*` | Minimal valid data |
| `complex_*` | Edge cases |
| `invalid_*` | Error cases |

---

## Phase 3: Contract Tests

### File: `tests/contract/test_contract_<name>.py`

Verify protocol compliance for all capability classes.

```python
import unittest
from modules.shared.src.<name>.contract_* import *
from modules.<name>.src.capabilities_* import *

class TestProtocolCompliance(unittest.TestCase):
    def test_protocol_implementation(self):
        """Protocol must be implemented by capability."""
        self.assertTrue(issubclass(CapabilityClass, ProtocolABC))

    def test_required_methods_exist(self):
        """All protocol methods must exist."""
        required = ['method1', 'method2']
        for method in required:
            self.assertTrue(hasattr(CapabilityClass, method))
```

### FRD Reference

Map test IDs from FRD §10.5:
- `CT-01`: PSD Input Port
- `CT-02`: PSD Reader Port
- `CT-03`: Scripting Aggregate
- etc.

---

## Phase 4: Unit Tests

### File: `tests/unit/test_capabilities_<name>.py`

Test each capability method in isolation.

### Test Structure

```python
import unittest
from modules.<name>.src.capabilities_* import *

class TestCapabilityName(unittest.TestCase):
    # ── Happy Path ──
    def test_method_normal_input(self):
        """UT-XX-01: Normal input returns expected output."""
        result = Capability.method(valid_input)
        self.assertEqual(result, expected)

    # ── Edge Cases ──
    def test_method_empty_input(self):
        """UT-XX-02: Empty input returns default."""
        result = Capability.method(empty_input)
        self.assertEqual(result, default)

    def test_method_boundary_values(self):
        """UT-XX-03: Boundary values handled correctly."""
        result = Capability.method(boundary_input)
        self.assertIsNotNone(result)

    # ── Error Cases ──
    def test_method_invalid_input(self):
        """UT-XX-04: Invalid input raises/handles error."""
        result = Capability.method(invalid_input)
        self.assertEqual(result, error_fallback)
```

### Test Categories

| Category | Priority | Count Target |
|----------|----------|--------------|
| Happy path | P0 | 40% |
| Edge cases | P1 | 30% |
| Error handling | P1 | 20% |
| Boundary | P2 | 10% |

---

## Phase 5: Integration Tests

### File: `tests/integration/test_integration_<name>.py`

Test cross-capability interaction with real dependencies.

```python
import unittest
from modules.<name>.src.root_<name>_container import Container

class TestIntegrationPipeline(unittest.TestCase):
    def setUp(self):
        self.container = Container()

    def test_full_pipeline(self):
        """IT-01: Full pipeline produces valid output."""
        result = self.container.orchestrator.process(input_data)
        self.assertIsNotNone(result)
        self.assertTrue(result.is_valid)

    def test_capability_interaction(self):
        """IT-02: Capabilities work together."""
        a = self.container.capability_a
        b = self.container.capability_b
        result = b.process(a.process(input))
        self.assertIsNotNone(result)
```

### Test Scenarios

| ID | Scenario | Capabilities |
|----|----------|--------------|
| IT-01 | Happy path pipeline | All |
| IT-02 | Capability A → B | 2 capabilities |
| IT-03 | Error propagation | A → B (B fails) |
| IT-04 | DI resolution | Container |

---

## Phase 6: Verify

### Commands

```bash
# Run all module tests
pytest modules/<name>/tests/ -v

# Run with coverage
pytest modules/<name>/tests/ --cov=modules.<name>.src --cov-report=term-missing

# Run specific test type
pytest modules/<name>/tests/unit/ -v
pytest modules/<name>/tests/contract/ -v
pytest modules/<name>/tests/integration/ -v
```

### Coverage Targets

| Layer | Minimum |
|-------|---------|
| Capabilities | 90% |
| Infrastructure | 70% |
| Agent | 80% |
| Overall | 80% |

---

## Directory Structure

```
modules/<name>/tests/
├── __init__.py
├── conftest.py                    # Shared fixtures
├── contract/
│   ├── __init__.py
│   └── test_contract_<name>.py    # Protocol compliance
├── unit/
│   ├── __init__.py
│   ├── test_capabilities_<name>.py
│   └── test_capabilities_<name2>.py
├── integration/
│   ├── __init__.py
│   └── test_integration_<name>.py
└── fixtures/
    └── __init__.py
```

---

## Checklist

- [ ] Module analyzed, layers identified
- [ ] `conftest.py` created with fixtures
- [ ] Contract tests written for all protocols
- [ ] Unit tests written for all capabilities
- [ ] Integration tests written for pipeline
- [ ] All tests passing
- [ ] Coverage meets minimum threshold
- [ ] Test IDs match FRD §10

---

## See Also

| Document | Role |
|----------|------|
| [FRD.md](../../FRD.md) | Test IDs and acceptance criteria |
| [AGENTS.md](../../AGENTS.md) | Test execution commands |
