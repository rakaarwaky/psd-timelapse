"""Smoke test: prove new ISO-like folder name + orphan sweep on a real temp XDG."""
import os
import re
import tempfile
from pathlib import Path
from uuid import uuid4

os.environ["XDG_DATA_HOME"] = tempfile.mkdtemp(prefix="xdg-")
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths
from modules.shared.src.common.taxonomy_common_vo import Uuid
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.system.taxonomy_system_vo import RenderRequestVO, SystemConfigVO
from modules.system.src.capabilities_system_workspace import CapabilitiesSystemWorkspace

data = XDGPaths.data_dir()
data.mkdir(parents=True)

# 1. Create an ORPHAN run folder (manifest/ + log/ only, no mp4) with the OLD format
# (the pre-ISO %S-%M-%H-%d-%m-%Y order: seconds-minutes-hours-day-month-year)
old_orphan = data / "sycan-old-06-51-10-29-08-2026"
(old_orphan / "manifest").mkdir(parents=True)
(old_orphan / "log").mkdir()
# 2. Create an orphan with the NEW format
new_orphan = data / "sycan-new-2026-08-29_10h51m06s"
(new_orphan / "manifest").mkdir(parents=True)
(new_orphan / "log").mkdir()
# 3. A good run WITH mp4 (new format)
good = data / "sycan-good-2026-08-29_10h51m06s"
(good / "manifest").mkdir(parents=True)
(good / "log").mkdir()
(good / "sycan-good.mp4").write_text("fake")
# 4. venv + symlink
(data / "venv").mkdir()
(data / "venv" / "pyvenv.cfg").write_text("x")
(data / "linked").symlink_to(good, target_is_directory=True)

print("BEFORE:", sorted(p.name for p in data.iterdir()))

# prepare() — this is what start_render calls; it must sweep orphans first
workspace = CapabilitiesSystemWorkspace()
paths = workspace.prepare(
    Uuid(),
    RenderRequestVO(input_path=PsdFilePathVO(value="art/sycan-front-shirt.psd")),
    SystemConfigVO(),
)
run_dir = Path(paths.output_path.value).parent
print("NEW RUN DIR:", run_dir.name)
assert re.fullmatch(r"sycan-front-shirt-\d{4}-\d{2}-\d{2}_\d{2}h\d{2}m\d{2}s", run_dir.name), run_dir.name

print("AFTER :", sorted(p.name for p in data.iterdir()))
assert not old_orphan.exists(), "old-format orphan must be removed"
assert not new_orphan.exists(), "new-format orphan must be removed"
assert good.exists() and (good / "sycan-good.mp4").exists(), "good run must survive"
assert (data / "venv").exists(), "venv must survive"
assert (data / "linked").is_symlink(), "symlink must survive"
assert (run_dir / "sycan-front-shirt.mp4").parent == run_dir
print("SMOKE PASS — orphan sweep ran inside prepare() before creating the new run")