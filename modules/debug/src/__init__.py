"""Debug: visual-debug frame composition, inspection, and scene audits.

The debug member owns the visual-debug features that render diagnostic
frames (mockup, cursor, UI shell, contact sheets) and inspect 2.5D scene
geometry. It is a first-class member of the AES 7-layer architecture,
consumed by the CLI surface and, where needed, by other members.

Nothing in this package re-exports from submodules; import the public
symbols by their full module path (e.g. ``modules.debug.src.contract_debug_aggregate.DebugAggregate``).
"""
