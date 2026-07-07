=== FILES SCANNED: 69 ===

--- File counts by layer ---
  agent: 1
  capabilities: 4
  contract: 19
  exception: 3
  infrastructure: 1
  root: 1
  surface: 1
  taxonomy: 32
  unknown: 7

--- AES201 / AES405 import boundary checks ---
--- AES403 capability implements protocol ---
--- AES404 infrastructure implements port ---
--- AES503/504 container wiring ---
--- AES505 surface calls agent ---
--- AES405 agent low-level import ---

========== VIOLATIONS ==========

[AES102] — 1 violation(s)

- feat/scripting/modules/shared/src/common/taxonomy_common_types.py: AES102 strict: layer=taxonomy suffix='_types' not in allowed ['_vo', '_entity', '_error', '_event', '_constant', '_utility', '_helper']

[AES203-dangling-export] — 40 violation(s)

- feat/scripting/modules/scripting/src/__init__.py: __init__.py exports 'create_timeline' but it is not defined or imported in this file
- feat/scripting/modules/scripting/src/__init__.py: __init__.py exports 'analyze_layer' but it is not defined or imported in this file
- feat/scripting/modules/scripting/src/__init__.py: __init__.py exports 'classify_layer' but it is not defined or imported in this file
- feat/scripting/modules/scripting/src/__init__.py: __init__.py exports 'plan_narrative_from_layers' but it is not defined or imported in this file
- feat/scripting/modules/scripting/src/__init__.py: __init__.py exports 'save_manifest' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'BaseValueObject' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'BlendMode' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'Opacity' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'ContentType' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'ZLayer' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'CompositionOrder' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'CameraKeyframe' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'EasingType' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'RevealStyle' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'LayerKind' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'Vector2' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'Resolution' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'PixelDimension' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'WorldCoordinate' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'Duration' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'FrameRate' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'Uuid' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'Timestamp' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'LayerId' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'FilePath' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'ByteSize' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'Color' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'ColorMode' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'LayerName' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'LayerCount' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'LayerPosition' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'LayerOpacity' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'LayerVisibility' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'LayerConfig' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'VisualLayer' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'VisualHierarchy' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'DocumentConfig' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'IdentityMetadata' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'PersistentIdentity' but it is not defined or imported in this file
- feat/scripting/modules/shared/src/common/__init__.py: __init__.py exports 'DocumentEntity' but it is not defined or imported in this file

[AES303] — 1 violation(s)

- feat/scripting/modules/shared/src/common/contract_renderable_protocol.py: no class/function definition

[AES503-504-orphan] — 2 violation(s)

- capabilities_narrative_resolver_checker.py: class NarrativeResolverChecker not referenced in root_scripting_container.py
- capabilities_timeline_builder_checker.py: class TimelineBuilderChecker not referenced in root_scripting_container.py

TOTAL: 44 violations
