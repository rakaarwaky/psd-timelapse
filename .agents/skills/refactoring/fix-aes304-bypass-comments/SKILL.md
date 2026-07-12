---
name: "fix-aes304-bypass-comments"
description: "Locate and remove escape hatch comments (type: ignore, noqa, eslint-disable, unwrap) and replace them with robust types or proper error handling."
---

# Cleanup Bypass Comments Skill

This skill explains how to remove code-quality bypass comments to satisfy AES304 rules by resolving the underlying type mismatch or handling errors properly.

## Steps

1. **Locate Bypass Patterns**: Search the codebase for bypass comments like `# noqa`, `# type: ignore`, `eslint-disable`, `unwrap()`, or empty `pass` blocks.
2. **Analyze Root Cause**:
   - For type warnings: Check missing type annotations, mismatched union types, or undeclared attributes.
   - For linter warnings: Check unused variables, double definitions, or formatting style issues.
   - For runtime unsafe unwraps: Check unsafe access to potentially `None` or missing values.
3. **Fix Underlying Issues**:
   - Introduce safe type narrowing (`isinstance`, optional checks) or type guards.
   - Add proper exception handlings (`try/except`) instead of raw unwraps.
   - Remove unused symbols.
4. **Delete Bypass Comments**: Safely remove the bypass comments and confirm the static checkers pass without warnings.
