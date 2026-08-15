"""
Purpose: CLI command entry point for compositor operations — handles user interaction and delegates to compositor orchestrator.
"""

from modules.shared.src.compositor.contract_compositor_aggregate import CompositorAggregate
from modules.shared.src.scripting.taxonomy_scripting_vo import SequencingStrategy
from modules.shared.src.compositor.taxonomy_compositor_constant import DEFAULT_WIDTH, DEFAULT_HEIGHT, DEFAULT_FPS
from modules.shared.src.common.taxonomy_common_vo import FilePath, FrameRate, PixelDimension


class CompositorCommand:
    """CLI command handler for compositor operations.

    Frontend layer — handles user interaction and terminal output.
    Delegates all logic to the compositor orchestrator via aggregate contract.
    """

    def __init__(self, orchestrator: CompositorAggregate):
        self._orchestrator = orchestrator

    def run_compose(
        self,
        psd_path: str,
        output_path: str = "./output.mp4",
        width: int = DEFAULT_WIDTH,
        height: int = DEFAULT_HEIGHT,
        fps: int = DEFAULT_FPS,
        strategy: str = "staggered",
        use_gpu: bool = False,
    ) -> None:
        """Execute full compose pipeline: PSD → video."""
        print(f"Composing: {psd_path}")
        print(f"  Output: {output_path}")
        print(f"  Resolution: {width}x{height} @ {fps}fps")
        print(f"  Strategy: {strategy}")
        print(f"  GPU: {'enabled' if use_gpu else 'disabled'}")
        try:
            seq_strategy = SequencingStrategy(strategy.upper())
            result = self._orchestrator.generate_video(
                psd_path=FilePath(value=psd_path),
                output_path=FilePath(value=output_path),
                resolution=PixelDimension(width=width, height=height),
                fps=FrameRate(fps=float(fps)),
                strategy=seq_strategy,
                use_gpu=use_gpu,
            )
            print(f"Video written to: {result}")
            print("Compose complete.")
        except Exception as e:
            print(f"Compose failed: {e}")

    def run_load(self, psd_path: str) -> None:
        """Load PSD project and display info."""
        print(f"Loading project: {psd_path}")
        try:
            world = self._orchestrator.load_project(FilePath(value=psd_path))
            if world.scene is None:
                raise RuntimeError("Loaded world has no scene")
            layer_count = len(list(world.scene.calculate_iterate_visible()))
            print(f"  Layers: {layer_count}")
            print(f"  Center: ({world.center.x}, {world.center.y})")
            print("Project loaded.")
        except Exception as e:
            print(f"Error: {e}")

    def run_timeline(
        self,
        psd_path: str,
        strategy: str = "staggered",
    ) -> None:
        """Load project and generate animation timeline."""
        print(f"Generating timeline: {psd_path}")
        try:
            self._orchestrator.load_project(FilePath(value=psd_path))
            seq_strategy = SequencingStrategy(strategy.upper())
            timeline = self._orchestrator.generate_timeline(seq_strategy)
            print(f"  Duration: {timeline.total_duration}s")
            print(f"  Actions: {len(timeline.actions)}")
            print("Timeline generated.")
        except Exception as e:
            print(f"Error: {e}")

    def run_info(self, psd_path: str) -> None:
        """Display project info without rendering."""
        print(f"Project info: {psd_path}")
        try:
            world = self._orchestrator.load_project(FilePath(value=psd_path))
            if world.scene is None:
                raise RuntimeError("Loaded world has no scene")
            layer_count = len(list(world.scene.calculate_iterate_visible()))
            print(f"  Layers: {layer_count}")
            print(f"  Center: ({world.center.x}, {world.center.y})")
            print(f"  World ID: {world.id}")
        except Exception as e:
            print(f"Error: {e}")
