# MCP Module - Feature Requirements Document (FRD)

## 1. Metadata
*   **Feature Name:** PSD Timelapse MCP Module
*   **Document Version:** 1.0
*   **Status:** Draft

---

## 2. Overview

### Context
MCP module adalah **AI integration layer** untuk Model Context Protocol.

### Goals
- Expose PSD analysis sebagai MCP tools
- Provide project resources via MCP
- Guide users via MCP prompts

### Non-Goals
- Business logic (delegated ke capabilities modules)
- Infrastructure (delegated ke system module)

---

## 3. Functional Requirements

### 3.1. Tools
*   **FR 1.1:** System shall expose `analyze_psd` tool
*   **FR 1.2:** System shall expose `render_timelapse` tool
*   **FR 1.3:** System shall expose `get_project_status` tool

### 3.2. Resources
*   **FR 2.1:** System shall provide PSD layer information
*   **FR 2.2:** System shall provide timeline data
*   **FR 2.3:** System shall provide render status

### 3.3. Prompts
*   **FR 3.1:** System shall guide timelapse planning
*   **FR 3.2:** System shall suggest optimizations

---

## 4. Module Boundaries

### MCP Module SHALL NOT:
*   **FR 4.1:** Analyze PSD files (delegated ke scripting module)
*   **FR 4.2:** Render frames (delegated ke rendering module)

---

*FRD v1.0 · PSD Timelapse MCP Module*
