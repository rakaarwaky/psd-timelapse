---
name: "fix_aes101_aes102_naming_compliance"
description: "Enforce naming compliance by renaming module files and updating import namespaces to follow prefix_concept_suffix patterns."
---

# Naming Compliance Refactoring Skill

This skill outlines the steps to align file names and import paths with strict AES101 and AES102 naming and suffix restrictions.

## Steps

1. **Identify Non-compliant Files**: Verify if the target file follows the `prefix_concept_suffix` lowercase pattern.
2. **Ensure Layer Suffix Matching**:
   - `root_*`: must end in `_entry` or `_container`.
   - `taxonomy_*`: must end in `_vo`, `_entity`, `_error`, `_event`, `_constant`, `_utility`, or `_helper`.
   - `contract_*`: must end in `_port`, `_protocol`, or `_aggregate`.
   - `capabilities_*`: must not use taxonomy/contract/infrastructure suffixes.
   - `infrastructure_*`: must adapt to a port and use adapter/provider suffixes.
   - `surfaces_*`: must use surface suffixes (e.g. `_command`, `_page`, `_view`).
3. **Rename File**: Rename the file via git (`git mv`) to preserve history.
4. **Fix Namespace Imports**: Update all project import references to point to the new module path.
