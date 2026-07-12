---
trigger: always_on
---

# Agentic Engineering System

---

## Summary

| Code   | Name                | Severity | Group  | Description                                                                                  |
| ------ | ------------------- | -------- | ------ | -------------------------------------------------------------------------------------------- |
| AES101 | Naming Convention   | HIGH     | Naming | Filename must follow`prefix_concept_suffix` pattern — lowercase, underscore, min 2 words. |
| AES102 | Suffix Prefix Rules | HIGH     | Naming | Suffix must match layer definition — allowed, forbidden, mandatory strict.                  |

| Code   | Name             | Severity | Group  | Description                                                                  |
| ------ | ---------------- | -------- | ------ | ---------------------------------------------------------------------------- |
| AES201 | Forbidden Import | CRITICAL | Import | Cross-layer imports must comply with allowed/mandatory/forbidden rules.      |
| AES202 | Mandatory Import | HIGH     | Import | File is missing required imports defined by config.                          |
| AES203 | Unused Import    | MEDIUM   | Import | Symbol is imported but never used in file scope.                             |
| AES204 | Dummy Import     | MEDIUM   | Import | Import string matches a forbidden dummy pattern (e.g. orphan detector test). |
| AES205 | Circular Import  | HIGH     | Import | Circular dependency between layers — must be unidirectional bottom-up.      |

| Code   | Name                 | Severity | Group   | Description                                                                                |
| ------ | -------------------- | -------- | ------- | ------------------------------------------------------------------------------------------ |
| AES301 | File Maximum Limit   | LOW      | Quality | File exceeds maximum allowed line count (default: 1000).                                   |
| AES302 | File Minimum Limit   | LOW      | Quality | File is below minimum required line count (default: 5).                                    |
| AES303 | Mandatory Definition | HIGH     | Quality | File missing struct/enum/trait/class definition, or definition is empty.                   |
| AES304 | Bypass Comment       | CRITICAL | Quality | Forbidden bypass pattern detected (`#[allow]`, `unwrap()`, `panic!`, `noqa`, etc). |
| AES305 | Duplication Code     | MEDIUM   | Quality | Duplicate code blocks detected across files.                                               |

| Code   | Name                | Severity | Group | Description                                                                               |
| ------ | ------------------- | -------- | ----- | ----------------------------------------------------------------------------------------- |
| AES401 | Taxonomy Role       | HIGH     | Role  | Constant file contains non-constant declarations; primitives used in /entity/error/event. |
| AES402 | Contract Role       | HIGH     | Role  | Contract trait/method uses primitive types instead of taxonomy VO or constant types.      |
| AES403 | Capabilities Role   | HIGH     | Role  | Capability has no protocol implementation                                                 |
| AES404 | Infrastructure Role | HIGH     | Role  | Infrastructure has no  port implementation                                              |
| AES405 | Agent Role          | MEDIUM   | Role  | orchestrator do not call  any port  or protocol                                         |
| AES406 | Surface Role        | MEDIUM   | Role  | Passive surface contains active domain logic; file exceeds 25 functions.                  |

| Code   | Name                  | Severity | Group  | Description                                                                          |
| ------ | --------------------- | -------- | ------ | ------------------------------------------------------------------------------------ |
| AES501 | Taxonomy Orphan       | LOW      | Orphan | Taxonomy file has no inbound imports from any contract file.                         |
| AES502 | Contract Orphan       | LOW      | Orphan | Contract trait not implemented by expected layer; port/protocol not called by agent. |
| AES503 | Capabilities Orphan   | MEDIUM   | Orphan | Capability not wired in any container AND unreachable in import graph.               |
| AES504 | Infrastructure Orphan | MEDIUM   | Orphan | Infrastructure not wired in any container AND unreachable in import graph.           |
| AES505 | Agent Orphan          | HIGH     | Orphan | Aggregate contracts  that implement by agents are not call by the surface           |
| AES506 | Surface Orphan        | HIGH     | Orphan | Smart surface not imported by entry/router; utility not imported by smart surface.   |

---


