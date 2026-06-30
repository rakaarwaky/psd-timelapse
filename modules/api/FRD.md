# API Module — Feature Requirements Document

**Status:** Ready for Implementation
**Architecture:** Agentic Engineering System (AES)

---

## 1. Overview

### 1.1 Context
The API module provides REST API and WebSocket for web dashboard integration. It handles HTTP endpoints and real-time communication.

### 1.2 Responsibilities
*   Provide REST endpoints (jobs, media, projects)
*   Handle WebSocket connections
*   Manage authentication (JWT)
*   Handle file uploads/downloads
*   Rate limiting

### 1.3 Ownership Boundaries

| Action | Owner |
| :--- | :--- |
| **REST/WebSocket API** | **api** |
| Business logic | delegated to capabilities modules |
| Infrastructure | delegated to system module |

---

## 2. Domain Model

### 2.1 Shared Structures (Cross-Module)

| Structure | Attributes | Used By |
| :--- | :--- | :--- |
| **Job** | `id`, `status`, `progress`, `result` | api, cli |

### 2.2 Feature-Specific Structures (API Only)

| Structure | Attributes | Purpose |
| :--- | :--- | :--- |
| **Request** | `method`, `path`, `body`, `headers` | HTTP request |
| **Response** | `status`, `body`, `headers` | HTTP response |
| **WebSocket Message** | `type`, `data`, `timestamp` | Real-time update |
| **Auth Token** | `user_id`, `role`, `expires` | JWT token |

### 2.3 Constants

**Feature-specific:** `API_VERSION`, `RATE_LIMIT`, `MAX_UPLOAD_SIZE`

---

## 3. Contracts

### 3.1 Ports (Outbound)
*   **Database Port:** CRUD operations. Implemented by infrastructure.
*   **Storage Port:** File upload/download. Implemented by infrastructure.
*   **Queue Port:** Job dispatch. Implemented by infrastructure.

### 3.2 Protocols (Inbound)
*   **Route Handler:** Request → Response
*   **WebSocket Handler:** Message → Broadcast
*   **Auth Validator:** Token → User

### 3.3 Aggregate (Facade)
*   **API Aggregate:** HTTP/WebSocket → Business logic coordination

---

## 4. Functional Requirements

### 4.1 Endpoints
*   FR 1.1: `POST /api/v1/jobs` - Submit PSD
*   FR 1.2: `GET /api/v1/jobs` - List jobs
*   FR 1.3: `GET /api/v1/jobs/{id}` - Job status
*   FR 1.4: `GET /api/v1/jobs/{id}/download` - Download video
*   FR 1.5: `GET /api/v1/health` - Health check

### 4.2 WebSocket
*   FR 2.1: `ws://host/ws/progress/{job_id}` - Progress updates
*   FR 2.2: Send real-time progress events

### 4.3 Authentication
*   FR 3.1: JWT token validation
*   FR 3.2: Rate limiting per user

### 4.4 Storage
*   FR 4.1: Handle file uploads (MinIO/local)
*   FR 4.2: Handle file downloads

---

## 5. Output Flow

```
Client → API → Modules → API → Client
```

---

## 6. AES Compliance

### 6.1 Naming (AES101/AES102)
*   Pattern: `[layer]_[concept]_[suffix]`
*   Surface: `_router`, `_controller` suffixes

### 6.2 Imports (AES201)
```
surface_*      → taxonomy_*, contract_aggregate_*
root_*         → ALL layers
```

---

## 7. Non-Functional Requirements

| ID | Requirement |
| :--- | :--- |
| NFR-1 | API response < 500ms |
| NFR-2 | WebSocket latency < 100ms |
| NFR-3 | Support 100 concurrent connections |

---

## 8. Error Handling

| Scenario | Fallback |
| :--- | :--- |
| Auth failed | Return 401 |
| Rate limited | Return 429 |
| Server error | Return 500 with error ID |

---

## 9. Acceptance Criteria

*   AC-1: Health check returns 200
*   AC-2: Job submission returns job ID
*   AC-3: WebSocket sends progress events
*   AC-4: Auth rejects invalid tokens

## See Also

| Document | Role |
|----------|------|
| [PRD.md](PRD.md) | API surface endpoints, WebSocket protocol, authentication requirements |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Surface layer — API routes, smart surfaces, WebSocket handlers, dependency direction |
| [RULES_AES.md](RULES_AES.md) | Surface role rules (AES406), import boundaries (AES201), orphan detection (AES506) |
| [AGENTS.md](AGENTS.md) | API entry commands, module paths |
