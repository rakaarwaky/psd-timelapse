import argparse
import os
from pathlib import Path

from lint_arwaky.rules.aes101_naming import check_aes101
from lint_arwaky.rules.aes102_suffix import check_aes102
from lint_arwaky.rules.aes201_imports import check_aes201
from lint_arwaky.rules.aes401_taxonomy_role import check_aes401
from lint_arwaky.rules.aes402_contract_role import check_aes402
from lint_arwaky.rules.aes403_capabilities_role import check_aes403
from lint_arwaky.rules.aes404_infrastructure_role import check_aes404
from lint_arwaky.rules.aes405_agent_role import check_aes405
from lint_arwaky.rules.aes406_surface_role import check_aes406
from lint_arwaky.rules.aes501_orphan_taxonomy import check_aes501
from lint_arwaky.rules.aes502_orphan_contract import check_aes502
from lint_arwaky.rules.aes503_orphan_capabilities import check_aes503
from lint_arwaky.rules.aes504_orphan_infrastructure import check_aes504
from lint_arwaky.rules.aes505_orphan_agent import check_aes505
from lint_arwaky.rules.aes506_orphan_surface import check_aes506

LAYER_PREFIXES = {
    "taxonomy": "taxonomy_",
    "contract": "contract_",
    "capabilities": "capabilities_",
    "infrastructure": "infrastructure_",
    "agent": "agent_",
    "surfaces": "surface_",
    "root": "root_",
}


def detect_layer(filename: str) -> str:
    stem = filename.split(".")[0]
    for layer, prefix in LAYER_PREFIXES.items():
        if stem.startswith(prefix):
            return layer
    return ""


def lint_path(path: str) -> list[dict]:
    violations = []
    root = Path(path)
    if not root.exists():
        return [{"rule": "AES000", "filename": path, "line": 0, "message": "Path does not exist"}]
    files = sorted(root.rglob("*.py")) if root.is_dir() else [root]
    for file_path in files:
        filename = file_path.name
        layer = detect_layer(filename)
        for rule in (
            check_aes101(filename),
            check_aes102(filename, layer),
            check_aes201(filename, layer),
            check_aes401(filename, layer),
            check_aes402(filename, layer),
            check_aes403(filename, layer),
            check_aes404(filename, layer),
            check_aes405(filename, layer),
            check_aes406(filename, layer),
            check_aes501(filename, layer),
            check_aes502(filename, layer),
            check_aes503(filename, layer),
            check_aes504(filename, layer),
            check_aes505(filename, layer),
            check_aes506(filename, layer),
        ):
            violations.extend(rule)
    return violations


def main() -> int:
    parser = argparse.ArgumentParser(description="Lint AES rules")
    parser.add_argument("path", nargs="?", default=".", help="File or directory to lint")
    args = parser.parse_args()
    violations = lint_path(args.path)
    if not violations:
        print("No violations found.")
        return 0
    for v in violations:
        print(f"{v['rule']} {v['filename']}:{v['line']} {v['message']}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
