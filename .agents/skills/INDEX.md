# Skills Index

> AES (Agentic Engineering System) Skills Library
> Version: 2.0.0 | Last Updated: 2026-07-12

---

## Quick Navigation

| Category | Purpose | Skills |
|----------|---------|--------|
| [Validation](#validation) | Check compliance & detect violations | 2 |
| [Refactoring](#refactoring) | Fix violations & improve code | 12 |
| [Creation](#creation) | Create new modules & tests | 1 |
| [Tools](#tools) | External tool integrations | 1 |

---

## Validation

Skills that scan, analyze, and report violations without modifying code.

| Skill | Description | Triggers |
|-------|-------------|----------|
| [check_module_logic](validation/check_module_logic/SKILL.md) | Validate AES layer compliance for agent/capabilities/infrastructure | After modifying any `agent_*`, `capabilities_*`, or `infrastructure_*` file |
| [align_capabilities_infrastructure](validation/align_capabilities_infrastructure_for_public_helper_utility_by_consumer/SKILL.md) | Classify methods as Public/Helper/Utility | When reorganizing capabilities or infrastructure methods |

### Validation Workflow

```
User Request → check_module_logic → Report → (optional) Refactoring Skill
```

---

## Refactoring

Skills that fix specific AES violations. Each skill targets a specific rule set.

### Import & Dependency Rules

| Skill | AES Rules | Description |
|-------|-----------|-------------|
| [fix_aes201_aes405_agent_contract](refactoring/fix_aes201_aes405_agent_contract/SKILL.md) | AES201, AES405 | Wire agents to aggregate contracts via DI |
| [fix_aes201_aes405_dependency_inversion](refactoring/fix_aes201_aes405_dependency_inversion_agent/SKILL.md) | AES201, AES405 | Enforce dependency inversion on agents |
| [fix_aes201_aes501_taxonomic_separation](refactoring/fix_aes201_aes501_taxonomic_separation/SKILL.md) | AES201, AES501 | Move shared types to taxonomy layer |
| [fix_aes201_capability_cross_import](refactoring/fix_aes201_capability_cross_import/SKILL.md) | AES201 | Replace cross-capability imports with protocols |
| [fix_aes201_surface_import_enforcement](refactoring/fix_aes201_surface_import_enforcement/SKILL.md) | AES201 | Prevent surfaces from importing concrete layers |

### Naming & Structure Rules

| Skill | AES Rules | Description |
|-------|-----------|-------------|
| [fix_aes101_aes102_naming_compliance](refactoring/fix_aes101_aes102_naming_compliance/SKILL.md) | AES101, AES102 | Enforce naming conventions |
| [fix_aes303_class_wrapping](refactoring/fix_aes303_class_wrapping/SKILL.md) | AES303 | Wrap free functions into classes |
| [fix_aes304_bypass_comments](refactoring/fix_aes304_bypass_comments/SKILL.md) | AES304 | Remove type: ignore, noqa comments |

### Type & Protocol Rules

| Skill | AES Rules | Description |
|-------|-----------|-------------|
| [fix_aes401_aes402_primitive_to_vo](refactoring/fix_aes401_aes402_primitive_to_vo/SKILL.md) | AES401, AES402 | Replace primitives with Value Objects |
| [fix_aes403_capability_protocol](refactoring/fix_aes403_capability_protocol/SKILL.md) | AES403 | Implement protocol ABCs for capabilities |
| [fix_aes404_capabilities_infrastructure_mismatch](refactoring/fix_aes404_capabilities_infrastructure_mismatch/SKILL.md) | AES404 | Classify mixed layer responsibilities |

### Agent Rules

| Skill | AES Rules | Description |
|-------|-----------|-------------|
| [fix_aes405_agent_magic_constant](refactoring/fix_aes405_agent_magic_constant/SKILL.md) | AES405 | Replace magic constants with taxonomy constants |

### Refactoring Workflow

```
Violation Detected → Select Skill → Execute Steps → Verify with check_module_logic
```

---

## Creation

Skills that create new modules, tests, or scaffolding.

| Skill | Description | When to Use |
|-------|-------------|-------------|
| [create_module_test_suite](creation/create_module_test_suite/SKILL.md) | Create contract, unit, and integration tests | When adding tests to any module |

### Creation Workflow

```
New Module → create_module_test_suite → Verify Tests Pass
```

---

## Tools

Skills that wrap external CLI tools and provide usage guidance.

| Skill | Description | Commands |
|-------|-------------|----------|
| [lint-arwaky-cli](tools/lint-arwaky-cli/SKILL.md) | Multi-language linting & AES enforcement | `scan`, `fix`, `orphan`, `install-hook` |

### Tool Workflow

```
Code Change → lint-arwaky-cli scan → Fix Violations → Commit
```

---

## AES Rule Reference

| Rule | Category | Description |
|------|----------|-------------|
| AES101 | Naming | File naming conventions |
| AES102 | Naming | Suffix restrictions |
| AES201 | Import | Forbidden cross-layer imports |
| AES202 | Import | Missing mandatory imports |
| AES303 | Structure | Class wrapping requirements |
| AES304 | Quality | Bypass comment prohibition |
| AES401 | Type | Primitive to VO conversion |
| AES402 | Type | VO validation requirements |
| AES403 | Protocol | Capability protocol implementation |
| AES404 | Layer | Capabilities/Infrastructure mismatch |
| AES405 | Agent | Agent role violations |
| AES501 | Taxonomy | Domain model definition location |

---

## Skill Selection Guide

### "I need to..."

| Task | Use This Skill |
|------|----------------|
| Check if my code follows AES rules | `check_module_logic` |
| Fix agent import violations | `fix_aes201_aes405_agent_contract` |
| Fix capability import violations | `fix_aes201_capability_cross_import` |
| Rename files to match conventions | `fix_aes101_aes102_naming_compliance` |
| Add tests to a module | `create_module_test_suite` |
| Run linting | `lint-arwaky-cli scan` |
| Replace primitives with VOs | `fix_aes401_aes402_primitive_to_vo` |
| Fix magic constants in agents | `fix_aes405_agent_magic_constant` |

---

## Dependencies

```
validation/check_module_logic
    ↓ (triggers)
refactoring/* (any fix skill)
    ↓ (verifies)
validation/check_module_logic
```

---

*Skills Library — AES Architecture Compliance*
*Project: PSD Timelapse*
