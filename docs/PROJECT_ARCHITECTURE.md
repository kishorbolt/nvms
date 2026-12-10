# Project Architecture — V Nalini Vidyalaya School CMS

Developed by **PIYROWARE** for **V Nalini Vidyalaya Matriculation School (Ambur, Tamil Nadu)**.

---

## 1. Architectural Separation

The repository consists of two completely independent projects communicating exclusively via versioned HTTP/JSON REST APIs (`/api/v1/`):

```mermaid
flowchart LR
    Visitor["Public Visitor (Browser)"] --> FE["React + TypeScript Frontend (Vite :5173)"]
    Admin["School Administrator (Browser)"] --> FE
    FE -->|"REST /api/v1/public/*"| API["FastAPI Backend (:8000)"]
    FE -->|"REST /api/v1/admin/* (Bearer JWT)"| API
    FE -->|"GET /uploads/*"| API
    API --> PG["PostgreSQL 16 (nalinividyalaya_db)"]
    API --> Store["Media Storage Provider (Local / Future Cloudinary)"]
```

### Permanent Backend (`backend/`)
- **Layered Design**: `api/v1` (HTTP routing) → `services` (business rules) → `repositories` (SQLAlchemy queries) → `models` (PostgreSQL ORM).
- **Replaceable Frontend Guarantee**: Zero frontend styling, HTML generation, or UI-specific state exists in the backend. Future upgraded frontends connect to the exact same `/api/v1/` contract without rewriting backend logic.
- **Media Storage Abstraction**: `BaseStorageProvider` decouples file metadata in PostgreSQL (`media` table) from binary storage (`LocalStorageProvider` for local demo, `CloudinaryStorageProvider` placeholder for cloud production).

### Temporary Demonstration Frontend (`frontend/`)
- Built with React 18, TypeScript, Vite, Tailwind CSS, React Router, Axios, Lucide React, and Recharts.
- Centralized API layer under `frontend/src/services/` (`apiClient.ts`, `authService.ts`, `noticeService.ts`, `mediaService.ts`, `dashboardService.ts`).
- Strict separation between public school pages (`/`, `/notices`, etc.) and protected administrator routes (`/admin/*`).

---

## 2. Security & Visibility Guarantees

- **No Public Registration**: Administrator accounts can only be created via the local CLI (`backend/scripts/create_admin.py`).
- **JWT + Server-Side Revocation**: Login issues signed HS256 JWTs containing a unique `jti`. Logout persists the `jti` in PostgreSQL `revoked_tokens`, invalidating the token immediately.
- **Draft / Archive / Expiry Isolation**: Public APIs strictly filter `status = PUBLISHED`, `published_at <= now`, and `expires_at > now` (when set).
- **Upload Hardening**: Validates file extensions, MIME types, Pillow image verification / `%PDF-` magic header, size limits, and UUID-renamed storage paths with traversal guards.
