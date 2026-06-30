import re

EXCEPTIONS = {
    "__init__.py",
    "main.rs",
    "lib.rs",
    "mod.rs",
    "root_cli_main_entry.py",
    "root_mcp_main_entry.py",
    "root_tui_main_entry.py",
    "root_composition_container.py",
    "index.ts",
    "index.js",
}


def check_aes101(filename: str) -> list[dict]:
    stem = filename.split(".")[0] if "." in filename else filename
    if filename in EXCEPTIONS:
        return []
    if not re.fullmatch(r"[a-z][a-z0-9_]*", stem):
        return [make("AES101", filename, 1, "Filename must be lowercase alphanumeric with underscores")]
    words = stem.split("_")
    if len(words) < 2:
        return [make("AES101", filename, 1, "Filename must have at least 2 underscore-separated words")]
    return []


def make(rule, filename, line, message):
    return {"rule": rule, "filename": filename, "line": line, "message": message}
