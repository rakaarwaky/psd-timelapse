# MCP Module — Feature Requirements Document

**Status:** Ready for Implementation
**Architecture:** Agentic Engineering System (AES)

---

## 1. Overview

### 1.1 Context
The MCP module provides Model Context Protocol server for AI/LLM integration. It exposes tools, resources, and prompts.

### 1.2 Responsibilities
*   Expose PSD analysis as MCP tools
*   Provide project resources via MCP
*   Guide users via MCP prompts
*   Handle MCP server lifecycle

### 1.3 Ownership Boundaries

| Action | Owner |
| :--- | :--- |
| **AI integration** | **mcp** |
| Business logic | delegated to capabilities modules |

---

## 2. Domain Model

### 2.1 Feature-Specific Structures (MCP Only)

| Structure | Attributes | Purpose |
| :--- | :--- | :--- |
| **Tool** | `name`, `description`, `parameters` | MCP tool definition |
| **Resource** | `uri`, `name`, `description` | MCP resource |
| **Prompt** | `name`, `description`, `arguments` | MCP prompt template |

### 2.3 Constants

**Feature-specific:** `SERVER_NAME`, `SERVER_VERSION`

---

## 3. Contracts

### 3.1 Ports (Outbound)
*   **MCP Transport Port:** Send/receive MCP messages. Implemented by infrastructure.

### 3.2 Protocols (Inbound)
*   **Tool Handler:** Parameters → Result
*   **Resource Provider:** URI → Content
*   **Prompt Builder:** Arguments → Prompt

### 3.3 Aggregate (Facade)
*   **MCP Aggregate:** MCP request → MCP response

---

## 4. Functional Requirements

### 4.1 Tools
*   FR 1.1: Expose `analyze_psd` tool
*   FR 1.2: Expose `render_timelapse` tool
*   FR 1.3: Expose `get_project_status` tool

### 4.2 Resources
*   FR 2.1: Provide PSD layer information
*   FR 2.2: Provide timeline data
*   FR 2.3: Provide render status

### 4.3 Prompts
*   FR 3.1: Guide timelapse planning
*   FR 3.2: Suggest optimizations

---

## 5. Output Flow

```
LLM → MCP Server → Modules → MCP Server → LLM
```

---

## 6. AES Compliance

### 6.1 Naming (AES101/AES102)
*   Pattern: `[layer]_[concept]_[suffix]`
*   Surface: `_server`, `_tool`, `_resource`, `_prompt` suffixes

### 6.2 Imports (AES201)
```
surface_*      → taxonomy_*, contract_aggregate_*
root_*         → ALL layers
```

---

## 7. Non-Functional Requirements

| ID | Requirement |
| :--- | :--- |
| NFR-1 | Tool execution < 5s |
| NFR-2 | Resource load < 1s |

---

## 8. Error Handling

| Scenario | Fallback |
| :--- | :--- |
| Tool not found | Return error message |
| Resource not available | Return empty content |
| Server crash | Auto-restart |

---

## 9. Acceptance Criteria

*   AC-1: Tools are callable via MCP
*   AC-2: Resources return valid data
*   AC-3: Prompts generate helpful guidance

## See Also

| Document | Role |
|----------|------|
| [ARCHITECTURE.md](ARCHITECTURE.md) | Surface layer — MCP server entry, tool/resource/prompt roles |
| [RULES_AES.md](RULES_AES.md) | Naming conventions, import boundaries, surface role rules (AES406) |
| [AGENTS.md](AGENTS.md) | MCP entry commands, module paths |
