# API Module - Feature Requirements Document (FRD)

## 1. Metadata
*   **Feature Name:** PSD Timelapse API Module
*   **Document Version:** 1.0
*   **Status:** Draft

---

## 2. Overview

### Context
API module adalah **REST API** untuk web dashboard dan external integrations.

### Goals
- Provide REST endpoints (jobs, media, projects)
- Handle WebSocket connections
- Manage authentication
- Handle file uploads/downloads

### Non-Goals
- Business logic (delegated ke capabilities modules)
- Infrastructure (delegated ke system module)

---

## 3. Functional Requirements

### 3.1. Endpoints
*   **FR 1.1:** System shall provide `POST /api/v1/jobs` untuk submit PSD
*   **FR 1.2:** System shall provide `GET /api/v1/jobs` untuk list jobs
*   **FR 1.3:** System shall provide `GET /api/v1/jobs/{id}` untuk status
*   **FR 1.4:** System shall provide `GET /api/v1/jobs/{id}/download` untuk download

### 3.2. WebSocket
*   **FR 2.1:** System shall provide `ws://host/ws/progress/{job_id}` untuk progress updates
*   **FR 2.2:** System shall send real-time progress events

### 3.3. Authentication
*   **FR 3.1:** System shall handle JWT authentication
*   **FR 3.2:** System shall rate-limit requests

### 3.4. Storage
*   **FR 4.1:** System shall handle file uploads (MinIO/local)
*   **FR 4.2:** System shall handle file downloads

---

## 4. Module Boundaries

### API Module SHALL NOT:
*   **FR 5.1:** Analyze PSD files (delegated ke scripting module)
*   **FR 5.2:** Render frames (delegated ke rendering module)
*   **FR 5.3:** Handle business logic (delegated ke capabilities modules)

---

*FRD v1.0 · PSD Timelapse API Module*
