---
name: "fix_aes404_capabilities_infrastructure_mismatch"
description: "Check if a file belongs to Capabilities or Infrastructure, handle mixed layer violations, and implement proper Port and Protocol contracts to ensure AES404/AES403 compliance."
---

# Classifying and Resolving Layer Roles (Capabilities vs. Infrastructure)

In the **AES (Agentic Engineering System)**, files must strictly belong to either the **Capabilities** layer (`capabilities_` prefix) or the **Infrastructure** layer (`infrastructure_` prefix). Mixing fungsional/business logic and physical I/O in the same file violates architectural purity.

Use this skill when you need to analyze a file, resolve layer mismatch violations, or implement port/protocol contracts.

---

## Step 1 — Analyze and Classify the File's Roles

When examining a file, check if it contains mixed responsibilities:

1. **Infrastructure Responsibilities (I/O Side-Effects):**
   - Does it call `open()`, write/read files from disk?
   - Does it make network requests, call third-party services, or execute subprocesses?
   - Does it wrap external libraries (like `psd-tools` or `ffmpeg`)?
   
2. **Capabilities Responsibilities (Business/Domain Logic):**
   - Does it perform core calculations (e.g. converting timeline seconds to frame indices)?
   - Does it format, sort, or map internal domain objects (e.g. preparing metadata, configuring animation styles)?
   - Does it implement domain rules that are independent of *how* the output is saved?

### Mismatch Verdicts:
- **Pure Capabilities:** Contains *only* Capabilities Responsibilities. It must be named `capabilities_<concept>_<suffix>.py` and implement a `_protocol` contract.
- **Pure Infrastructure:** Contains *only* Infrastructure Responsibilities. It must be named `infrastructure_<concept>_<suffix>.py` and implement a `_port` contract.
- **Mixed File (Architectural Violation):** Contains both. **You must split this file.**

---

## Step 2 — How to Handle Mixed Files

If a file contains both business logic and physical I/O (e.g. calculating a JSON schema and writing it to disk):

1. **Extract Domain/Format Logic to Capabilities:**
   - Keep or move formatting, calculation, and data assembly methods to a capability file (e.g., `capabilities_timeline_pipeline.py` or `capabilities_<concept>_formatter.py`).
   - Remove any direct file operations (`open().write()`) from these methods—make them return strings or data structures instead.

2. **Extract I/O Operations to Infrastructure:**
   - Create or rename a file in the infrastructure layer (e.g., `infrastructure_scripting_manifest_writer.py`).
   - Place the actual file saving/reading operations (`open()`, `shutil`, `os.makedirs`) inside the infrastructure class.

3. **Wire in the Container:**
   - In the DI Container (`root_*_container.py`), instantiate the infrastructure class.
   - Define a coordinator callback (or let the orchestrator handle it) that calls the Capability to generate the data, then passes it to the Infrastructure class to write it to disk.

---

## Step 3 — Hard Rules for Infrastructure (`infrastructure_`) (AES404)

- **ZERO business logic.** Only I/O adaptation (file system operations, external libraries wrapper, network).
- **Must inherit from a Port ABC.** Bare classes are forbidden.
- **No multiple inheritance with non-port mixins** that break linter parsing.
- **Case-Sensitive Linter Quirk (CRITICAL):** The Rust `lint-arwaky-cli` tool checks if the imported symbol name contains the lowercase string `_port` or `_protocol` to verify port inheritance. Since Python class names are CamelCase (e.g., `ManifestWriterPort` uses uppercase `P`), you **must alias the import** to lowercase:
  ```python
  from modules.shared.src.scripting.contract_manifest_writer_port import (
      ManifestWriterPort as _port_manifest_writer,
  )
  
  class AdapterScriptingManifestWriter(_port_manifest_writer):
      ...
  ```

---

## Step 4 — Hard Rules for Capabilities (`capabilities_`) (AES403)

- **ZERO physical I/O.** No `open()`, database queries, network requests, or direct filesystem access.
- **Must implement a Protocol ABC** (`contract_*_protocol.py`).

---

## Verification

Run the compliance scan to ensure the refactored directory has **0 violations**:
```bash
lint-arwaky-cli check modules/<module_name>/
```
