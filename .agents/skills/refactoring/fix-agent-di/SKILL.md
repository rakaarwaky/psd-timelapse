---
name: fix-agent-di
version: 1.0.0
category: refactoring
tags: [aes, agent, dependency-injection, di, aes201, aes405]
triggers:
  - "fix agent import"
  - "wire agent"
  - "agent dependency injection"
dependencies: []
related:
  - module_logic_validator
---

# fix-agent-di

Fix agent orchestrator to use dependency injection instead of direct imports.

## Purpose

Fix violations where agents import capabilities/infrastructure directly (AES201) or instantiate classes directly (AES405).

## When to Use

- Agent file has `from modules.*.capabilities_* import`
- Agent file has `from modules.*.infrastructure_* import`
- Agent instantiates classes directly

## The Fundamental Question

> **"Does this agent import concrete classes?"**

If yes → **Use DI via wire() method**

## Workflow

1. Find aggregate contract in `modules/shared/src/<domain>/contract_*_aggregate.py`
2. Agent inherits aggregate: `class MyAgent(MyAggregate):`
3. Remove forbidden imports
4. Add `wire()` method for DI
5. Update container to pass dependencies

## Rules

- Agent MUST inherit from aggregate contract
- Agent MUST NOT import capabilities or infrastructure directly
- Dependencies MUST be injected via `wire()` method
- Container MUST wire all dependencies

## Verification

```bash
grep -n "from modules.*capabilities_" modules/*/src/agent_*.py
grep -n "from modules.*infrastructure_" modules/*/src/agent_*.py
python .agents/skills/validation/module_logic_validator/module_logic_validator.py modules/
```
