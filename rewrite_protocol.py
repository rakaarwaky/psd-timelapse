import re

with open("modules/shared/src/common/contract_adapter_protocol.py", "r") as f:
    content = f.read()

# Replace VideoPort with VideoProtocol
content = content.replace("class VideoPort(ABC):", "class VideoProtocol(ABC):")
content = content.replace('"VideoPort"', '"VideoProtocol"')

# Now we need to add the missing methods to VideoProtocol
# Find where VideoProtocol ends (the next class UIRendererPort)
pattern = re.compile(r'(class VideoProtocol\(ABC\):.*?\n\s+def close_writer.*?)(?=\n\nclass UIRendererPort)', re.DOTALL)

missing_methods = """
    @abstractmethod
    def start_recording(
        self,
        output_path: str,
        size: tuple[int, int] | object,
        fps: int = 30,
        codec: str = "libx264",
        quality: str = "medium",
        crf: int | None = None,
        preset: str | None = None,
        progress_callback: object | None = None,
        target_frames: int | None = None,
        aspect_ratio: str | None = None,
    ) -> None:
        ...

    @abstractmethod
    def add_frame(self, image: object) -> None:
        ...

    @abstractmethod
    def add_frames(self, images: list[object]) -> None:
        ...

    @abstractmethod
    def save(self) -> str:
        ...

    @abstractmethod
    def cancel(self) -> None:
        ...

    @abstractmethod
    def generate_black_video(self, path: str, width: int, height: int, duration: int = 1) -> bool:
        ...

    @property
    @abstractmethod
    def frame_count(self) -> int:
        ...

    @property
    @abstractmethod
    def duration_seconds(self) -> float:
        ...

    @abstractmethod
    def get_progress(self) -> dict[str, object]:
        ...
"""

def replacer(match):
    return match.group(1) + missing_methods

new_content = pattern.sub(replacer, content)

with open("modules/shared/src/common/contract_adapter_protocol.py", "w") as f:
    f.write(new_content)
