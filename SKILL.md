---
version: 1.10.72
---
# Lint Arwaky Skill

Multi-language linting and AES (Agentic Engineering System) architecture enforcement.

# MCP Tools

### `health_check()`

Server health and component status.

### `read_skill(section)`

Read skill MD context.

### `list_commands(domain)`

List available commands with descriptions and examples. Optional `domain` filter (e.g. `"setup"`, `"check"`).

### `execute_command(action, args)`

Execute a command action (check, scan, fix, etc.) with arguments.

# CLI Subcommands

### Core

- `lint-arwaky-cli scan [path]`: Deep directory scan (alias for check).
- `lint-arwaky-cli fix [path] [--dry-run]`: Apply safe automatic fixes; `--dry-run` to preview.
- `lint-arwaky-cli [path] [--threshold N]`: CI mode; exit 1 if score < threshold (default 80).
- `lint-arwaky-cli orphan <path>`: Check if a file is dead/unreachable code

### Git & Integration

- `lint-arwaky-cli install-hook`: Install git pre-commit hook (`lint-arwaky check .`).
- `lint-arwaky-cli uninstall-hook`: Remove installed git hook.

### Project

- `lint-arwaky-cli watch [path]`: Watch path every 2s and re-lint on changes (Ctrl+C to stop).

### Setup & Config

- `lint-arwaky-cli setup init`: Auto-configure lint-arwaky.
- `lint-arwaky-cli setup install [--sudo]`: Install linter deps (ruff, mypy, bandit, eslint, prettier, tsc).
- `lint-arwaky-cli setup mcp-config --client <claude|hermes|vscode|all>`: Print MCP server config.
- `lint-arwaky-cli config show`: Show active configuration.
- `lint-arwaky-cli adapters`: List active linter adapters.

### Maintenance

- `lint-arwaky-cli maintenance doctor`: Diagnose environment health and toolchain.

### Info

- `lint-arwaky-cli version`: Show version.

## See Also

| Document                          | Role                                                                        |
| --------------------------------- | --------------------------------------------------------------------------- |
| [RULES_AES.md](.agents/rules/RULES_AES.md) | The 24 AES rules this skill enforces (naming, imports, roles, orphans)      |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Layer hierarchy, import direction, naming philosophy validated by this tool |
