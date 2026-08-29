"""Unit tests for domain-specific taxonomy error classes across all modules."""

import unittest

from modules.shared.src.animator.taxonomy_animator_error import (
    AnimatorError,
    AnimatorManifestError,
    BrushPathError,
    DragPathError,
    KeyframeInterpolationError,
    TrajectoryGenerationError,
)
from modules.shared.src.cli.taxonomy_cli_error import (
    CliError,
    CliExecutionError,
    CliUsageError,
    UnknownCommandError,
)
from modules.shared.src.common.taxonomy_common_error import (
    CommonDomainError,
    ConfigurationError,
    DomainValidationError,
    PipelineTimeoutError,
    ResourceConflictError,
    ResourceNotFoundError,
)
from modules.shared.src.common.taxonomy_pipeline_state_error import (
    PipelineCancelledError,
    PipelineStateError,
)
from modules.shared.src.compositor.taxonomy_compositor_error import (
    CameraProjectionError,
    CompositorError,
    FrameCompositionError,
    MockupLayerError,
    PhotoshopUiAssetError,
    SceneAssemblyError,
)
from modules.shared.src.renderer.taxonomy_renderer_error import (
    CodecSelectionError,
    GpuContextBindError,
    GpuInitializationError,
    RasterizationError,
    RendererError,
    SurfaceManagementError,
    VideoEncodingError,
)
from modules.shared.src.scripting.taxonomy_scripting_error import (
    LayerClassificationError,
    PsdParseError,
    PsdValidationError,
    ScriptingError,
    ScriptingManifestError,
    TimelineCalculationError,
)
from modules.shared.src.system.taxonomy_system_error import (
    JobConflictError,
    JobNotFoundError,
    SystemConfigError,
    SystemError,
    WorkspacePreparationError,
)


class TestTaxonomyErrors(unittest.TestCase):
    """Verify error inheritance hierarchy and instantiation across all domains."""

    def test_common_errors(self):
        self.assertTrue(issubclass(PipelineCancelledError, RuntimeError))
        self.assertTrue(issubclass(PipelineStateError, CommonDomainError))
        self.assertTrue(issubclass(ConfigurationError, CommonDomainError))
        self.assertTrue(issubclass(DomainValidationError, CommonDomainError))
        self.assertTrue(issubclass(ResourceNotFoundError, CommonDomainError))
        self.assertTrue(issubclass(ResourceConflictError, CommonDomainError))
        self.assertTrue(issubclass(PipelineTimeoutError, CommonDomainError))

    def test_scripting_errors(self):
        self.assertTrue(issubclass(PsdParseError, ScriptingError))
        self.assertTrue(issubclass(PsdValidationError, ScriptingError))
        self.assertTrue(issubclass(LayerClassificationError, ScriptingError))
        self.assertTrue(issubclass(TimelineCalculationError, ScriptingError))
        self.assertTrue(issubclass(ScriptingManifestError, ScriptingError))
        err = PsdParseError("Corrupted PSD header")
        self.assertEqual(str(err), "Corrupted PSD header")

    def test_animator_errors(self):
        self.assertTrue(issubclass(TrajectoryGenerationError, AnimatorError))
        self.assertTrue(issubclass(BrushPathError, AnimatorError))
        self.assertTrue(issubclass(DragPathError, AnimatorError))
        self.assertTrue(issubclass(KeyframeInterpolationError, AnimatorError))
        self.assertTrue(issubclass(AnimatorManifestError, AnimatorError))

    def test_compositor_errors(self):
        self.assertTrue(issubclass(SceneAssemblyError, CompositorError))
        self.assertTrue(issubclass(CameraProjectionError, CompositorError))
        self.assertTrue(issubclass(MockupLayerError, CompositorError))
        self.assertTrue(issubclass(PhotoshopUiAssetError, CompositorError))
        self.assertTrue(issubclass(FrameCompositionError, CompositorError))

    def test_renderer_errors(self):
        self.assertTrue(issubclass(GpuInitializationError, RendererError))
        self.assertTrue(issubclass(GpuContextBindError, RendererError))
        self.assertTrue(issubclass(RasterizationError, RendererError))
        self.assertTrue(issubclass(VideoEncodingError, RendererError))
        self.assertTrue(issubclass(CodecSelectionError, RendererError))
        self.assertTrue(issubclass(SurfaceManagementError, RendererError))

    def test_system_errors(self):
        self.assertTrue(issubclass(SystemError, CommonDomainError))
        self.assertTrue(issubclass(JobNotFoundError, SystemError))
        self.assertTrue(issubclass(JobNotFoundError, ResourceNotFoundError))
        self.assertTrue(issubclass(JobConflictError, SystemError))
        self.assertTrue(issubclass(JobConflictError, ResourceConflictError))
        self.assertTrue(issubclass(WorkspacePreparationError, SystemError))
        self.assertTrue(issubclass(WorkspacePreparationError, ResourceNotFoundError))
        self.assertTrue(issubclass(SystemConfigError, SystemError))
        self.assertTrue(issubclass(SystemConfigError, ConfigurationError))

    def test_cli_errors(self):
        self.assertTrue(issubclass(CliUsageError, CliError))
        self.assertTrue(issubclass(UnknownCommandError, CliUsageError))
        self.assertTrue(issubclass(CliExecutionError, CliError))
        err = UnknownCommandError("foo")
        self.assertIn("unknown-command: foo", str(err))


if __name__ == "__main__":
    unittest.main()
