"""Helper to resolve legacy imports dynamically by mapping them to files on disk in archive/."""

import sys
import importlib
import types
import os


def clean_name(name):
    name = name.lower()
    if name.endswith(".py"):
        name = name[:-3]
    if name.startswith("_") and len(name) > 3:
        if name[1:3].isdigit() and name[3] == "_":
            name = name[4:]
        elif name[1].isdigit() and name[2] == "_":
            name = name[3:]
    return name


def match_part(directory, part):
    if not os.path.isdir(directory):
        return None
    part_clean = clean_name(part)
    for name in os.listdir(directory):
        name_clean = clean_name(name)
        if name_clean == part_clean:
            return name
    return None


class CallableModule(types.ModuleType):
    def __init__(self, original_module, callable_attr):
        super().__init__(original_module.__name__)
        self.__dict__.update(original_module.__dict__)
        self._callable_attr = callable_attr

    def __call__(self, *args, **kwargs):
        attr = self.__dict__.get(self._callable_attr)
        if attr is not None:
            return attr(*args, **kwargs)
        return None


class LegacyImportFinder:
    def find_spec(self, fullname, path, target=None):
        if not fullname.startswith("src."):
            return None

        # Check if the parent is already a MockModule. If so, do not mock submodules!
        parent_parts = fullname.split(".")[:-1]
        if parent_parts:
            parent_name = ".".join(parent_parts)
            parent_module = sys.modules.get(parent_name)
            if parent_module is not None and getattr(parent_module, "_is_mock", False):
                return None

        # Resolve the parts against disk
        parts = fullname.split(".")
        mapped_parts = ["src"]

        # Handle bootstrap mapping
        if len(parts) > 1 and parts[1] == "bootstrap":
            parts[1] = "agent"
            if len(parts) > 3 and parts[2] in (
                "_00_foundation",
                "_02_production",
                "_03_testing",
            ):
                parts.pop(2)

        # Base directory is archive/src
        current_dir = os.path.abspath("/home/raka/Project/psd-timelapse/archive/src")
        matched_till = 0

        for i, part in enumerate(parts[1:]):
            matched = match_part(current_dir, part)
            if matched is not None:
                name_to_append = matched
                if name_to_append.endswith(".py"):
                    name_to_append = name_to_append[:-3]
                mapped_parts.append(name_to_append)
                current_dir = os.path.join(current_dir, matched)
                matched_till = i + 1
            else:
                # If not matched, it might be a flattened legacy folder. Skip it!
                pass

        # If we didn't match at least up to the file level (N-2), the module is missing
        if matched_till < len(parts) - 2:
            return self._create_mock_spec(fullname)

        mapped_name = ".".join(mapped_parts)

        # If mapped name is exactly the same as fullname, let Python load it normally
        if mapped_name == fullname:
            return None

        spec = importlib.util.spec_from_loader(
            fullname, loader=LegacyImportLoader(fullname, mapped_name)
        )
        return spec

    def _create_mock_spec(self, fullname):
        spec = importlib.util.spec_from_loader(
            fullname, loader=LegacyImportLoader(fullname, fullname, mock=True)
        )
        return spec


class LegacyImportLoader:
    def __init__(self, fullname, mapped_name, mock=False):
        self.fullname = fullname
        self.mapped_name = mapped_name
        self.mock = mock

    def create_module(self, spec):
        if self.mock:
            return self._create_mock_module()
        try:
            mod = importlib.import_module(self.mapped_name)
            if self.fullname.endswith("Logger_Structured"):
                wrapped = CallableModule(mod, "Logger_Structured")
                # Explicitly set the wrapper on the parent packages in sys.modules
                parent_parts = self.fullname.split(".")[:-1]
                if parent_parts:
                    parent_name = ".".join(parent_parts)
                    parent_mod = sys.modules.get(parent_name)
                    if parent_mod is not None:
                        setattr(parent_mod, "Logger_Structured", wrapped)
                mapped_parent_parts = self.mapped_name.split(".")[:-1]
                if mapped_parent_parts:
                    mapped_parent_name = ".".join(mapped_parent_parts)
                    mapped_parent_mod = sys.modules.get(mapped_parent_name)
                    if mapped_parent_mod is not None:
                        setattr(mapped_parent_mod, "Logger_Structured", wrapped)
                return wrapped
            return mod
        except ModuleNotFoundError:
            return self._create_mock_module()

    def exec_module(self, module):
        sys.modules[self.fullname] = module

    def _create_mock_module(self):
        class MockModule(types.ModuleType):
            def __getattr__(self, name):
                if name == "__path__":
                    raise AttributeError("__path__ is not defined on MockModule")

                class MockClass:
                    def __init__(self, *args, **kwargs):
                        for k, v in kwargs.items():
                            setattr(self, k, v)

                    def __getattr__(self, attr):
                        return None

                MockClass.__name__ = name
                return MockClass

        mod = MockModule(self.fullname)
        mod._is_mock = True
        return mod


# Inject mock attributes into the actual Visual_vo module
try:
    import src.taxonomy.Visual.Visual_vo as visual_vo

    class MockClass:
        def __init__(self, *args, **kwargs):
            for k, v in kwargs.items():
                setattr(self, k, v)

        def __getattr__(self, name):
            return None

    visual_vo.StaticHUD = MockClass
    visual_vo.HUDComponent = MockClass
    visual_vo.VisualOverlay = MockClass
    visual_vo.BaseRevealMask = MockClass
    visual_vo.RevealMask = MockClass
    visual_vo.VisualRevealStyle = MockClass
    visual_vo.OverlayMode = MockClass
    visual_vo.CompositingLayer = MockClass
    visual_vo.ContextStaticHUD = MockClass
except Exception:
    pass

sys.meta_path.insert(0, LegacyImportFinder())
