# AES Full Migration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use compose:subagent (recommended) or compose:execute to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Complete the migration of the psd-timelapse project to AES architecture by fixing non-AES files, building the CLI module, and migrating archive code.

**Architecture:** 4-phase incremental migration following AES 7-layer architecture. Each phase produces working, testable software. Phases are ordered by dependency: Phase 1 (fix existing) → Phase 2 (build new) → Phase 3 (migrate archive) → Phase 4 (validate).

**Tech Stack:** Python 3.9+, pytest, lint-arwaky-cli, mypy, ruff, FastAPI, Vue 3, FFmpeg

## Global Constraints

- All files must follow AES naming: `[layer]_[concept]_[suffix].py`
- Import direction: `surface → agent → capabilities/infrastructure → contract → taxonomy`
- No circular imports between layers
- All contracts must have implementations
- All modules must have DI containers
- All surfaces must be wired to entry points
- Tests required for all new code
- Lint-arwaky-cli must report zero violations

---

## Phase 1: Fix Non-AES Files

### Task 1: Fix System Module Non-AES Files

**Covers:** [S1, S3]

**Files:**
- Rename: `modules/system/src/Adapter_SystemTime.py` → `modules/system/src/infrastructure_system_time_adapter.py`
- Rename: `modules/system/src/action_result_factory.py` → `modules/system/src/taxonomy_action_result_vo.py`
- Rename: `modules/system/src/capabilities_tasks.py` → `modules/system/src/capabilities_task_processor.py`

**Interfaces:**
- Consumes: Existing file contents
- Produces: AES-compliant file names

- [ ] **Step 1: Rename Adapter_SystemTime.py**

```bash
cd modules/system/src
git mv Adapter_SystemTime.py infrastructure_system_time_adapter.py
```

- [ ] **Step 2: Update imports in files referencing Adapter_SystemTime**

Search for imports:
```bash
grep -rn "Adapter_SystemTime" modules/
grep -rn "from.*Adapter_SystemTime" modules/
```

Update any found imports to use new name.

- [ ] **Step 3: Rename action_result_factory.py**

```bash
cd modules/system/src
git mv action_result_factory.py taxonomy_action_result_vo.py
```

- [ ] **Step 4: Update imports in files referencing action_result_factory**

Search for imports:
```bash
grep -rn "action_result_factory" modules/
grep -rn "from.*action_result_factory" modules/
```

Update any found imports to use new name.

- [ ] **Step 5: Rename capabilities_tasks.py**

```bash
cd modules/system/src
git mv capabilities_tasks.py capabilities_task_processor.py
```

- [ ] **Step 6: Update imports in files referencing capabilities_tasks**

Search for imports:
```bash
grep -rn "capabilities_tasks" modules/
grep -rn "from.*capabilities_tasks" modules/
```

Update any found imports to use new name.

- [ ] **Step 7: Run lint check**

```bash
lint-arwaky-cli check modules/system/
```

Expected: Zero AES101/AES102 violations for system module.

- [ ] **Step 8: Commit**

```bash
git add modules/system/
git commit -m "fix: rename non-AES files in system module"
```

---

### Task 2: Fix MCP Module Non-AES File

**Covers:** [S1, S3]

**Files:**
- Rename: `modules/mcp/src/graphs/render_graph.py` → `modules/mcp/src/surface_render_graph.py`

**Interfaces:**
- Consumes: Existing file contents
- Produces: AES-compliant file name

- [ ] **Step 1: Rename render_graph.py**

```bash
cd modules/mcp/src/graphs
git mv render_graph.py ../surface_render_graph.py
```

- [ ] **Step 2: Remove empty graphs directory if empty**

```bash
rmdir modules/mcp/src/graphs 2>/dev/null || true
```

- [ ] **Step 3: Update imports in files referencing render_graph**

Search for imports:
```bash
grep -rn "render_graph" modules/mcp/
grep -rn "from.*render_graph" modules/mcp/
```

Update any found imports to use new name and location.

- [ ] **Step 4: Run lint check**

```bash
lint-arwaky-cli check modules/mcp/
```

Expected: Zero AES101/AES102 violations for mcp module.

- [ ] **Step 5: Commit**

```bash
git add modules/mcp/
git commit -m "fix: rename non-AES file in mcp module"
```

---

## Phase 2: Build CLI Module

### Task 3: Create CLI Module Structure

**Covers:** [S2, S4]

**Files:**
- Create: `modules/cli/pyproject.toml`
- Create: `modules/cli/src/__init__.py` (update existing)
- Create: `modules/cli/src/taxonomy_cli_vo.py`
- Create: `modules/cli/src/taxonomy_cli_error.py`
- Create: `modules/cli/src/contract_cli_port.py`
- Create: `modules/cli/src/contract_cli_protocol.py`

**Interfaces:**
- Consumes: None (new module)
- Produces: CLI taxonomy and contract layers

- [ ] **Step 1: Create pyproject.toml for CLI module**

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "psd-timelapse-cli"
version = "0.1.0"
description = "CLI module for PSD Timelapse Engine"
requires-python = ">=3.9"
dependencies = [
    "rich>=13.0",
    "click>=8.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0",
    "pytest-cov>=4.0",
    "mypy>=1.0",
    "ruff>=0.1.0",
]
```

- [ ] **Step 2: Update __init__.py**

```python
"""CLI module for PSD Timelapse Engine."""

__version__ = "0.1.0"
```

- [ ] **Step 3: Create taxonomy_cli_vo.py**

```python
"""CLI value objects — immutable domain data containers."""

from dataclasses import dataclass
from typing import List, Optional


@dataclass(frozen=True)
class CommandVO:
    """Represents a CLI command."""
    name: str
    description: str
    arguments: List["ArgumentVO"]
    options: List["OptionVO"]


@dataclass(frozen=True)
class ArgumentVO:
    """Represents a command argument."""
    name: str
    description: str
    required: bool = True
    default: Optional[str] = None


@dataclass(frozen=True)
class OptionVO:
    """Represents a command option."""
    name: str
    short_name: Optional[str]
    description: str
    required: bool = False
    default: Optional[str] = None


@dataclass(frozen=True)
class ResultVO:
    """Represents a CLI command result."""
    success: bool
    message: str
    data: Optional[dict] = None
```

- [ ] **Step 4: Create taxonomy_cli_error.py**

```python
"""CLI error types."""

from typing import Optional


class CliError(Exception):
    """Base CLI error."""
    
    def __init__(self, message: str, code: Optional[str] = None):
        super().__init__(message)
        self.code = code


class CommandNotFoundError(CliError):
    """Raised when a command is not found."""
    
    def __init__(self, command_name: str):
        super().__init__(
            f"Command not found: {command_name}",
            code="COMMAND_NOT_FOUND"
        )


class ArgumentValidationError(CliError):
    """Raised when argument validation fails."""
    
    def __init__(self, message: str):
        super().__init__(message, code="ARGUMENT_VALIDATION_ERROR")
```

- [ ] **Step 5: Create contract_cli_port.py**

```python
"""CLI output port — implemented by infrastructure."""

from abc import ABC, abstractmethod
from typing import Optional
from .taxonomy_cli_vo import ResultVO


class ICliPort(ABC):
    """Outbound port for CLI output operations."""
    
    @abstractmethod
    def print(self, message: str) -> None:
        """Print a message to the console."""
        ...
    
    @abstractmethod
    def print_error(self, message: str) -> None:
        """Print an error message to the console."""
        ...
    
    @abstractmethod
    def print_table(self, headers: list, rows: list) -> None:
        """Print a table to the console."""
        ...
    
    @abstractmethod
    def prompt(self, message: str, default: Optional[str] = None) -> str:
        """Prompt the user for input."""
        ...
```

- [ ] **Step 6: Create contract_cli_protocol.py**

```python
"""CLI input protocol — implemented by capabilities."""

from abc import ABC, abstractmethod
from typing import List, Optional
from .taxonomy_cli_vo import CommandVO, ResultVO


class ICliProtocol(ABC):
    """Inbound protocol for CLI operations."""
    
    @abstractmethod
    def get_commands(self) -> List[CommandVO]:
        """Get all available commands."""
        ...
    
    @abstractmethod
    def execute_command(self, command_name: str, args: List[str]) -> ResultVO:
        """Execute a CLI command."""
        ...
    
    @abstractmethod
    def validate_args(self, command_name: str, args: List[str]) -> bool:
        """Validate command arguments."""
        ...
```

- [ ] **Step 7: Run lint check**

```bash
lint-arwaky-cli check modules/cli/
```

Expected: Zero violations.

- [ ] **Step 8: Commit**

```bash
git add modules/cli/
git commit -m "feat: create CLI module taxonomy and contract layers"
```

---

### Task 4: Implement CLI Capabilities Layer

**Covers:** [S2, S4]

**Files:**
- Create: `modules/cli/src/capabilities_cli_parser.py`
- Create: `modules/cli/src/capabilities_cli_formatter.py`

**Interfaces:**
- Consumes: `ICliProtocol` from contract layer
- Produces: Parser and formatter capabilities

- [ ] **Step 1: Create capabilities_cli_parser.py**

```python
"""CLI argument parsing logic — pure business logic."""

from typing import List, Tuple, Optional
from .taxonomy_cli_vo import CommandVO, ArgumentVO, OptionVO
from .taxonomy_cli_error import ArgumentValidationError


class CliParser:
    """Parses CLI arguments and options."""
    
    def parse(self, command: CommandVO, args: List[str]) -> Tuple[List[str], dict]:
        """
        Parse command arguments and options.
        
        Returns:
            Tuple of (positional_args, options_dict)
        """
        positional = []
        options = {}
        i = 0
        
        while i < len(args):
            arg = args[i]
            
            if arg.startswith("--"):
                # Long option
                option_name = arg[2:]
                option = self._find_option(command, option_name)
                if option is None:
                    raise ArgumentValidationError(f"Unknown option: {arg}")
                
                if i + 1 < len(args) and not args[i + 1].startswith("-"):
                    options[option_name] = args[i + 1]
                    i += 2
                else:
                    options[option_name] = option.default or "true"
                    i += 1
            elif arg.startswith("-") and len(arg) == 2:
                # Short option
                short_name = arg[1:]
                option = self._find_option_by_short(command, short_name)
                if option is None:
                    raise ArgumentValidationError(f"Unknown option: {arg}")
                
                if i + 1 < len(args) and not args[i + 1].startswith("-"):
                    options[option.name] = args[i + 1]
                    i += 2
                else:
                    options[option.name] = option.default or "true"
                    i += 1
            else:
                # Positional argument
                positional.append(arg)
                i += 1
        
        # Validate required arguments
        self._validate_arguments(command, positional)
        
        return positional, options
    
    def _find_option(self, command: CommandVO, name: str) -> Optional[OptionVO]:
        """Find option by long name."""
        for option in command.options:
            if option.name == name:
                return option
        return None
    
    def _find_option_by_short(self, command: CommandVO, short_name: str) -> Optional[OptionVO]:
        """Find option by short name."""
        for option in command.options:
            if option.short_name == short_name:
                return option
        return None
    
    def _validate_arguments(self, command: CommandVO, args: List[str]) -> None:
        """Validate required arguments are present."""
        required_count = sum(1 for arg in command.arguments if arg.required)
        if len(args) < required_count:
            raise ArgumentValidationError(
                f"Missing required arguments. Expected {required_count}, got {len(args)}"
            )
```

- [ ] **Step 2: Create capabilities_cli_formatter.py**

```python
"""CLI output formatting logic — pure business logic."""

from typing import List, Optional
from .taxonomy_cli_vo import ResultVO, CommandVO


class CliFormatter:
    """Formats CLI output for display."""
    
    def format_result(self, result: ResultVO) -> str:
        """Format a result for display."""
        if result.success:
            return result.message
        else:
            return f"Error: {result.message}"
    
    def format_command_list(self, commands: List[CommandVO]) -> str:
        """Format a list of commands for display."""
        lines = ["Available commands:", ""]
        
        for cmd in commands:
            lines.append(f"  {cmd.name:<20} {cmd.description}")
        
        return "\n".join(lines)
    
    def format_help(self, command: CommandVO) -> str:
        """Format help for a specific command."""
        lines = [
            f"Command: {command.name}",
            f"Description: {command.description}",
            "",
            "Arguments:",
        ]
        
        for arg in command.arguments:
            req = "required" if arg.required else "optional"
            lines.append(f"  {arg.name:<20} {arg.description} ({req})")
        
        lines.append("")
        lines.append("Options:")
        
        for opt in command.options:
            short = f"-{opt.short_name}, " if opt.short_name else "    "
            req = "required" if opt.required else "optional"
            lines.append(f"  {short}--{opt.name:<18} {opt.description} ({req})")
        
        return "\n".join(lines)
```

- [ ] **Step 3: Run lint check**

```bash
lint-arwaky-cli check modules/cli/
```

Expected: Zero violations.

- [ ] **Step 4: Commit**

```bash
git add modules/cli/
git commit -m "feat: implement CLI capabilities layer"
```

---

### Task 5: Implement CLI Infrastructure Layer

**Covers:** [S2, S4]

**Files:**
- Create: `modules/cli/src/infrastructure_cli_adapter.py`

**Interfaces:**
- Consumes: `ICliPort` from contract layer
- Produces: Rich/Click adapter implementation

- [ ] **Step 1: Create infrastructure_cli_adapter.py**

```python
"""CLI infrastructure adapter — implements ICliPort using Rich."""

from typing import Optional, List
from rich.console import Console
from rich.table import Table
from .contract_cli_port import ICliPort


class RichCliAdapter(ICliPort):
    """Rich-based CLI adapter implementation."""
    
    def __init__(self):
        self._console = Console()
    
    def print(self, message: str) -> None:
        """Print a message to the console."""
        self._console.print(message)
    
    def print_error(self, message: str) -> None:
        """Print an error message to the console."""
        self._console.print(f"[red]{message}[/red]")
    
    def print_table(self, headers: List[str], rows: List[List[str]]) -> None:
        """Print a table to the console."""
        table = Table()
        
        for header in headers:
            table.add_column(header)
        
        for row in rows:
            table.add_row(*row)
        
        self._console.print(table)
    
    def prompt(self, message: str, default: Optional[str] = None) -> str:
        """Prompt the user for input."""
        if default:
            prompt_text = f"{message} [{default}]: "
        else:
            prompt_text = f"{message}: "
        
        result = self._console.input(prompt_text)
        return result if result else default or ""
```

- [ ] **Step 2: Run lint check**

```bash
lint-arwaky-cli check modules/cli/
```

Expected: Zero violations.

- [ ] **Step 3: Commit**

```bash
git add modules/cli/
git commit -m "feat: implement CLI infrastructure layer"
```

---

### Task 6: Implement CLI Agent Layer

**Covers:** [S2, S4]

**Files:**
- Create: `modules/cli/src/agent_cli_orchestrator.py`

**Interfaces:**
- Consumes: `ICliProtocol`, `ICliPort`
- Produces: CLI orchestrator

- [ ] **Step 1: Create agent_cli_orchestrator.py**

```python
"""CLI orchestration — coordinates CLI operations."""

from typing import List
from .contract_cli_protocol import ICliProtocol
from .contract_cli_port import ICliPort
from .capabilities_cli_parser import CliParser
from .capabilities_cli_formatter import CliFormatter
from .taxonomy_cli_vo import ResultVO


class CliOrchestrator:
    """Orchestrates CLI operations."""
    
    def __init__(
        self,
        protocol: ICliProtocol,
        port: ICliPort,
        parser: CliParser,
        formatter: CliFormatter,
    ):
        self._protocol = protocol
        self._port = port
        self._parser = parser
        self._formatter = formatter
    
    def execute(self, args: List[str]) -> ResultVO:
        """Execute a CLI command from args."""
        if not args:
            return self._show_help()
        
        command_name = args[0]
        command_args = args[1:]
        
        # Find the command
        commands = self._protocol.get_commands()
        command = next(
            (cmd for cmd in commands if cmd.name == command_name),
            None
        )
        
        if command is None:
            self._port.print_error(f"Unknown command: {command_name}")
            return ResultVO(success=False, message=f"Unknown command: {command_name}")
        
        # Parse arguments
        try:
            positional, options = self._parser.parse(command, command_args)
        except Exception as e:
            self._port.print_error(str(e))
            return ResultVO(success=False, message=str(e))
        
        # Execute command
        result = self._protocol.execute_command(command_name, positional)
        
        # Format and display result
        output = self._formatter.format_result(result)
        self._port.print(output)
        
        return result
    
    def _show_help(self) -> ResultVO:
        """Show help for all commands."""
        commands = self._protocol.get_commands()
        help_text = self._formatter.format_command_list(commands)
        self._port.print(help_text)
        return ResultVO(success=True, message=help_text)
```

- [ ] **Step 2: Run lint check**

```bash
lint-arwaky-cli check modules/cli/
```

Expected: Zero violations.

- [ ] **Step 3: Commit**

```bash
git add modules/cli/
git commit -m "feat: implement CLI agent layer"
```

---

### Task 7: Implement CLI Surface and Root Layers

**Covers:** [S2, S4]

**Files:**
- Create: `modules/cli/src/surface_cli_command.py`
- Create: `modules/cli/src/root_cli_container.py`
- Create: `src/root_cli_main_entry.py`

**Interfaces:**
- Consumes: `CliOrchestrator`
- Produces: CLI command handler and entry point

- [ ] **Step 1: Create surface_cli_command.py**

```python
"""CLI command handler — entry point for CLI operations."""

from typing import List
from .agent_cli_orchestrator import CliOrchestrator
from .taxonomy_cli_vo import ResultVO


class CliCommand:
    """Handles CLI command execution."""
    
    def __init__(self, orchestrator: CliOrchestrator):
        self._orchestrator = orchestrator
    
    def run(self, args: List[str]) -> ResultVO:
        """Run a CLI command."""
        return self._orchestrator.execute(args)
```

- [ ] **Step 2: Create root_cli_container.py**

```python
"""DI container — wires all CLI-related dependencies."""

from .infrastructure_cli_adapter import RichCliAdapter
from .capabilities_cli_parser import CliParser
from .capabilities_cli_formatter import CliFormatter
from .agent_cli_orchestrator import CliOrchestrator


class CliContainer:
    """DI container for CLI module."""
    
    def __init__(self):
        # Create infrastructure
        self._port = RichCliAdapter()
        
        # Create capabilities
        self._parser = CliParser()
        self._formatter = CliFormatter()
        
        # Create protocol (placeholder - will be implemented per feature)
        self._protocol = None
        
        # Create agent
        self._orchestrator = CliOrchestrator(
            protocol=self._protocol,
            port=self._port,
            parser=self._parser,
            formatter=self._formatter,
        )
    
    @property
    def orchestrator(self) -> CliOrchestrator:
        return self._orchestrator
    
    @property
    def port(self) -> RichCliAdapter:
        return self._port
```

- [ ] **Step 3: Create src/root_cli_main_entry.py**

```python
"""CLI entry point — bootstraps the application."""

import sys
from modules.cli.src.root_cli_container import CliContainer
from modules.cli.src.surface_cli_command import CliCommand


def main():
    """Main CLI entry point."""
    container = CliContainer()
    command = CliCommand(container.orchestrator)
    
    args = sys.argv[1:]
    result = command.run(args)
    
    sys.exit(0 if result.success else 1)


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run lint check**

```bash
lint-arwaky-cli check modules/cli/
lint-arwaky-cli check src/
```

Expected: Zero violations.

- [ ] **Step 5: Commit**

```bash
git add modules/cli/ src/
git commit -m "feat: implement CLI surface and root layers"
```

---

## Phase 3: Migrate Archive Code

### Task 8: Migrate Scripting Module

**Covers:** [S1, S5]

**Files:**
- Create: Multiple files in `modules/scripting/src/`

**Interfaces:**
- Consumes: Archive code in `archive/src/capabilities/_01_scripting/`
- Produces: AES-compliant scripting module

- [ ] **Step 1: Audit archive scripting code**

```bash
ls -la archive/src/capabilities/_01_scripting/
```

Identify taxonomy, contracts, capabilities, infrastructure files.

- [ ] **Step 2: Create scripting module structure**

```bash
mkdir -p modules/scripting/src
```

- [ ] **Step 3: Extract taxonomy files**

Copy domain types from archive to `taxonomy_*` files:
- `taxonomy_scripting_vo.py` — Value objects
- `taxonomy_scripting_error.py` — Error types
- `taxonomy_scripting_event.py` — Event types

- [ ] **Step 4: Extract contract files**

Copy interfaces to `contract_*` files:
- `contract_scripting_port.py` — Outbound ports
- `contract_scripting_protocol.py` — Inbound protocols
- `contract_scripting_aggregate.py` — Aggregate facade

- [ ] **Step 5: Extract capabilities files**

Copy business logic to `capabilities_*` files:
- `capabilities_layer_classifier.py` — Layer classification
- `capabilities_layer_analyzer.py` — Layer analysis
- `capabilities_timeline_generator.py` — Timeline generation
- `capabilities_narrative_planner.py` — Narrative planning

- [ ] **Step 6: Extract infrastructure files**

Create adapters in `infrastructure_*` files:
- `infrastructure_psd_adapter.py` — PSD file adapter

- [ ] **Step 7: Create agent orchestrator**

Create `agent_scripting_orchestrator.py` — Orchestration logic.

- [ ] **Step 8: Create surface and root**

- `surface_scripting_command.py` — CLI command
- `root_scripting_container.py` — DI container

- [ ] **Step 9: Run lint check**

```bash
lint-arwaky-cli check modules/scripting/
```

Expected: Zero violations.

- [ ] **Step 10: Commit**

```bash
git add modules/scripting/
git commit -m "feat: migrate scripting module to AES architecture"
```

---

### Task 9: Migrate System Module

**Covers:** [S1, S5]

**Files:**
- Create: Multiple files in `modules/system/src/`

**Interfaces:**
- Consumes: Archive code in `archive/src/capabilities/_05_system/`
- Produces: AES-compliant system module

- [ ] **Step 1: Audit archive system code**

```bash
ls -la archive/src/capabilities/_05_system/
```

Identify taxonomy, contracts, capabilities, infrastructure files.

- [ ] **Step 2: Create system module structure**

```bash
mkdir -p modules/system/src
```

- [ ] **Step 3: Extract taxonomy files**

Copy domain types from archive to `taxonomy_*` files:
- `taxonomy_system_vo.py` — Value objects
- `taxonomy_system_error.py` — Error types
- `taxonomy_system_event.py` — Event types

- [ ] **Step 4: Extract contract files**

Copy interfaces to `contract_*` files:
- `contract_system_port.py` — Outbound ports
- `contract_system_protocol.py` — Inbound protocols
- `contract_system_aggregate.py` — Aggregate facade

- [ ] **Step 5: Extract capabilities files**

Copy business logic to `capabilities_*` files:
- `capabilities_coordinate_mapper.py` — Coordinate mapping
- `capabilities_event_bus.py` — Event bus logic
- `capabilities_validation.py` — Validation logic

- [ ] **Step 6: Extract infrastructure files**

Create adapters in `infrastructure_*` files:
- `infrastructure_io_adapter.py` — I/O adapter
- `infrastructure_event_adapter.py` — Event adapter

- [ ] **Step 7: Create agent orchestrator**

Create `agent_system_orchestrator.py` — Orchestration logic.

- [ ] **Step 8: Create surface and root**

- `surface_system_command.py` — CLI command
- `root_system_container.py` — DI container

- [ ] **Step 9: Run lint check**

```bash
lint-arwaky-cli check modules/system/
```

Expected: Zero violations.

- [ ] **Step 10: Commit**

```bash
git add modules/system/
git commit -m "feat: migrate system module to AES architecture"
```

---

### Task 10: Migrate MCP Module

**Covers:** [S1, S5]

**Files:**
- Create: Multiple files in `modules/mcp/src/`

**Interfaces:**
- Consumes: Archive code in `archive/src/surfaces/_03_mcp/`
- Produces: AES-compliant MCP module

- [ ] **Step 1: Audit archive MCP code**

```bash
ls -la archive/src/surfaces/_03_mcp/
```

Identify taxonomy, contracts, capabilities, infrastructure files.

- [ ] **Step 2: Create MCP module structure**

```bash
mkdir -p modules/mcp/src
```

- [ ] **Step 3: Extract taxonomy files**

Copy domain types from archive to `taxonomy_*` files:
- `taxonomy_mcp_vo.py` — Value objects
- `taxonomy_mcp_error.py` — Error types
- `taxonomy_mcp_event.py` — Event types

- [ ] **Step 4: Extract contract files**

Copy interfaces to `contract_*` files:
- `contract_mcp_port.py` — Outbound ports
- `contract_mcp_protocol.py` — Inbound protocols
- `contract_mcp_aggregate.py` — Aggregate facade

- [ ] **Step 5: Extract capabilities files**

Copy business logic to `capabilities_*` files:
- `capabilities_tool_handler.py` — Tool handling logic
- `capabilities_resource_handler.py` — Resource handling logic
- `capabilities_prompt_handler.py` — Prompt handling logic

- [ ] **Step 6: Extract infrastructure files**

Create adapters in `infrastructure_*` files:
- `infrastructure_mcp_adapter.py` — MCP protocol adapter

- [ ] **Step 7: Create agent orchestrator**

Create `agent_mcp_orchestrator.py` — Orchestration logic.

- [ ] **Step 8: Create surface and root**

- `surface_mcp_command.py` — MCP server entry
- `root_mcp_container.py` — DI container

- [ ] **Step 9: Run lint check**

```bash
lint-arwaky-cli check modules/mcp/
```

Expected: Zero violations.

- [ ] **Step 10: Commit**

```bash
git add modules/mcp/
git commit -m "feat: migrate MCP module to AES architecture"
```

---

### Task 11: Migrate API Module

**Covers:** [S1, S5]

**Files:**
- Create: Multiple files in `modules/api/src/`

**Interfaces:**
- Consumes: Archive code in `archive/src/surfaces/_00_api/`
- Produces: AES-compliant API module

- [ ] **Step 1: Audit archive API code**

```bash
ls -la archive/src/surfaces/_00_api/
```

Identify taxonomy, contracts, capabilities, infrastructure files.

- [ ] **Step 2: Create API module structure**

```bash
mkdir -p modules/api/src
```

- [ ] **Step 3: Extract taxonomy files**

Copy domain types from archive to `taxonomy_*` files:
- `taxonomy_api_vo.py` — Value objects
- `taxonomy_api_error.py` — Error types
- `taxonomy_api_event.py` — Event types

- [ ] **Step 4: Extract contract files**

Copy interfaces to `contract_*` files:
- `contract_api_port.py` — Outbound ports
- `contract_api_protocol.py` — Inbound protocols
- `contract_api_aggregate.py` — Aggregate facade

- [ ] **Step 5: Extract capabilities files**

Copy business logic to `capabilities_*` files:
- `capabilities_job_handler.py` — Job handling logic
- `capabilities_media_handler.py` — Media handling logic
- `capabilities_auth_handler.py` — Auth handling logic

- [ ] **Step 6: Extract infrastructure files**

Create adapters in `infrastructure_*` files:
- `infrastructure_database_adapter.py` — Database adapter
- `infrastructure_storage_adapter.py` — Storage adapter
- `infrastructure_queue_adapter.py` — Queue adapter

- [ ] **Step 7: Create agent orchestrator**

Create `agent_api_orchestrator.py` — Orchestration logic.

- [ ] **Step 8: Create surface and root**

- `surface_api_command.py` — API server entry
- `root_api_container.py` — DI container

- [ ] **Step 9: Run lint check**

```bash
lint-arwaky-cli check modules/api/
```

Expected: Zero violations.

- [ ] **Step 10: Commit**

```bash
git add modules/api/
git commit -m "feat: migrate API module to AES architecture"
```

---

## Phase 4: Validation & Cleanup

### Task 12: Full Validation

**Covers:** [S6, S8]

**Files:**
- No new files (validation only)

**Interfaces:**
- Consumes: All modules
- Produces: Validation report

- [ ] **Step 1: Run AES linter on all modules**

```bash
lint-arwaky-cli check modules/
```

Expected: Zero violations.

- [ ] **Step 2: Run tests**

```bash
pytest modules/
```

Expected: All tests pass.

- [ ] **Step 3: Run type checks**

```bash
mypy modules/
ruff check modules/
```

Expected: Zero errors.

- [ ] **Step 4: Verify imports**

```bash
python -c "import modules.cli; import modules.scripting; import modules.system; import modules.mcp; import modules.api"
```

Expected: No import errors.

- [ ] **Step 5: Document validation results**

Create `docs/compose/reports/2026-06-30-aes-migration-validation.md` with results.

- [ ] **Step 6: Commit**

```bash
git add docs/compose/reports/
git commit -m "docs: add AES migration validation report"
```

---

### Task 13: Cleanup and Documentation

**Covers:** [S6, S9]

**Files:**
- Update: `README.md`
- Update: `AGENT.md`
- Update: `ARCHITECTURE.md`

**Interfaces:**
- Consumes: Migration completion
- Produces: Updated documentation

- [ ] **Step 1: Update README.md**

Add section about AES architecture and module structure.

- [ ] **Step 2: Update AGENT.md**

Update workspace structure to reflect new modules.

- [ ] **Step 3: Update ARCHITECTURE.md**

Add examples of migrated modules.

- [ ] **Step 4: Archive old code**

```bash
mkdir -p archive/migrated
mv archive/src archive/migrated/src_$(date +%Y%m%d)
```

- [ ] **Step 5: Commit**

```bash
git add README.md AGENT.md ARCHITECTURE.md archive/
git commit -m "docs: update documentation for AES migration"
```

---

## Success Criteria Checklist

- [ ] All modules follow AES naming conventions (AES101, AES102)
- [ ] No cross-layer import violations (AES201)
- [ ] All contracts have implementations (AES403, AES404)
- [ ] All modules have DI containers (AES503, AES504)
- [ ] All surfaces are wired to entry points (AES505, AES506)
- [ ] Tests pass for all modules
- [ ] Lint-arwaky-cli reports zero violations
- [ ] Documentation updated

---

*Implementation plan for AES Full Migration — PSD Timelapse Engine*
