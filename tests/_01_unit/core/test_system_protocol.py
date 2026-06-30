"""
Tujuan:
    Memastikan system_protocol menjaga export contract domain yang dibutuhkan worker.

Masalah:
    Import runtime lintas capability sering pecah ketika package __init__ berubah.

Solusi:
    Verifikasi system_protocol berbasis AST: parse file, cek __all__, simbol wajib,
    dan pastikan tidak ada forbidden imports.
"""

import ast
from pathlib import Path

PROTOCOL_FILE = Path("src/core/_02_capabilities/_05_system/system_protocol.py")
FORBIDDEN_IMPORTS = {
    "infrastructure",
    "surfaces",
    "bootstrap",
    "boto3",
    "ffmpeg",
    "psycopg2",
    "redis",
    "sqlalchemy",
    "PIL",
    "cv2",
    "numpy",
    "cupy",
}
REQUIRED_EXPORTS = {
    "identifiers": {
        "ID",
        "AssetId",
        "LayerId",
        "TimelineId",
        "Uuid",
        "WorldId",
        "AbstractId",
    },
    "actions": {
        "ActionType",
        "ActionTrigger",
        "ActionPriority",
        "describe_action_types",
    },
    "configs": {
        "EngineState",
        "RenderConfig",
        "ProducerConfig",
        "CompositorConfig",
        "PipelineConfig",
        "PipelineState",
        "PipelineProgress",
        "ProgressCallback",
    },
    "psd": {
        "AssetType",
        "PsdIntegrityConstraints",
        "PsdFile",
        "PsdMandate",
        "PsdValidationResult",
        "PsdComplianceLevel",
        "RenderableRequirements",
        "PsdLayerKind",
    },
    "aggregates": {
        "WorldEntityBase",
        "WorldAggregate",
        "IntegrityConcern",
        "StructureConcern",
        "BridgeConcern",
        "DocumentEntity",
        "TimelineAggregate",
        "SceneAggregate",
        "BaseAggregate",
    },
    "events": {
        "LifecycleEvent",
        "HealthEvent",
        "ProgressEvent",
        "DecisionEvent",
        "RenderEvent",
        "RenderProgressEvent",
        "RenderJobCompletedEvent",
        "RenderJobFailedEvent",
    },
    "policies": {
        "PolicyFailSafe",
        "GuardBatchMemoryCycle",
        "GuardIntegrity",
        "GuardMemory",
        "GuardResourceBoundedness",
        "PolicyResourceCap",
        "CleanupPolicy",
        "ResourceBudgetPolicy",
        "TimeLimitPolicy",
        "TimeoutException",
    },
    "ports": {
        "MonitoringPort",
        "LogLevel",
        "AssetProviderPort",
        "CachePort",
        "FileSystemPort",
        "LoggerPort",
        "NullLogger",
        "NotificationPort",
        "NullNotifier",
        "TimePort",
        "SystemMonitorPort",
        "WorkerPort",
        "PsdInputPort",
        "PsdReaderPort",
    },
    "dto": {
        "PsdLayerDTO",
        "MetricType",
        "SystemMetrics",
        "TelemetryBatchDTO",
        "TelemetryMetric",
    },
    "entities": {
        "ActorState",
        "AssetState",
        "BaseEntity",
        "AnimatorEntity",
        "LayerEntity",
        "CameraEntity",
        "BrushCursorEntity",
        "DragCursorEntity",
        "DragCursorEntityBase",
    },
    "agents": {"AssetManager", "IdentityManager", "SystemGovernor", "ScriptingAgent"},
}


def _parse_tree() -> ast.AST:
    return ast.parse(PROTOCOL_FILE.read_text(encoding="utf-8"))


def _extract_all_symbols(tree: ast.AST) -> set[str]:
    for node in tree.body:  # type: ignore[attr-defined]
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if (
                    isinstance(target, ast.Name)
                    and target.id == "__all__"
                    and isinstance(node.value, ast.List)
                ):
                    return {
                        elt.value
                        for elt in node.value.elts
                        if isinstance(elt, ast.Constant) and isinstance(elt.value, str)
                    }
    return set()


def _find_forbidden_imports(tree: ast.AST) -> list[str]:
    violations: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if any(token in alias.name for token in FORBIDDEN_IMPORTS):
                    violations.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if any(token in module for token in FORBIDDEN_IMPORTS):
                violations.append(module)
    return violations


class TestSystemProtocolAstContract:
    def test_protocol_file_exists(self) -> None:
        assert PROTOCOL_FILE.exists()

    def test_protocol_file_parseable(self) -> None:
        _parse_tree()

    def test_all_exists_and_nontrivial(self) -> None:
        exports = _extract_all_symbols(_parse_tree())
        assert exports, "__all__ must exist"
        assert len(exports) >= 100, f"Expected >= 100 exports, got {len(exports)}"

    def test_required_export_groups(self) -> None:
        exports = _extract_all_symbols(_parse_tree())
        for group_name, names in REQUIRED_EXPORTS.items():
            missing = sorted(names - exports)
            assert not missing, f"Missing {group_name} exports: {missing}"


class TestSystemProtocolNoInfrastructureImports:
    def test_no_infrastructure_imports(self) -> None:
        violations = _find_forbidden_imports(_parse_tree())
        assert not violations, f"Forbidden imports found: {violations}"
