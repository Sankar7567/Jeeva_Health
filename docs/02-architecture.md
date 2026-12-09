# JeevaCare — System Architecture

## 1. High-Level Local-First Topology

```
+-------------------------------------------------------------------+
|                      LOCAL WORKSTATION (LINUX)                    |
|                                                                   |
|  +-----------------------+       +-----------------------------+  |
|  |   Web Frontend (SPA)  |       |   Android App (API 26+)     |  |
|  |  React + TypeScript   |       |  Kotlin + Jetpack Compose   |  |
|  |  Patient/Clin/Admin   |       |  Room + WorkManager + Sync  |  |
|  +-----------+-----------+       +--------------+--------------+  |
|              | HTTP (localhost:5173)            | HTTP (LAN Wi-Fi)|
|              +----------------+-----------------+                 |
|                               v                                   |
|  +-------------------------------------------------------------+  |
|  |               FastAPI Backend (Port 8000)                   |  |
|  |  Auth/RBAC | Profiles | Docs | Timeline | Reminders | Share |  |
|  +------+---------------------+---------------------+----------+  |
|         |                     |                     |             |
|         v                     v                     v             |
|  +-------------+      +---------------+     +------------------+  |
|  | SQLite / PG |      | Local Storage |     | AI Service Layer |  |
|  | Repository  |      | /data/uploads |     | Ollama (<=1B LLM)|  |
|  | Layer       |      | (SHA-256 IDs) |     | + RapidOCR/PyPDF |  |
|  +-------------+      +---------------+     +------------------+  |
+-------------------------------------------------------------------+
```

## 2. Architectural Decisions
1. **Modular Monolith Backend (FastAPI)**: Avoids premature microservices while keeping clean boundaries (`routers/` -> `services/` -> `repositories/` -> `models/`).
2. **Database Abstraction (SQLAlchemy 2.0)**: Uses SQLite (`jeevacare.db`) by default for zero-config local reliability, with `DATABASE_URL` supporting PostgreSQL seamlessly.
3. **Independent AI Service Interface (`app/ai/provider.py`)**: Decouples the application from Ollama or any specific runtime. Supports `AI_ENABLED=false`, health checks, model availability checks, timeouts, and deterministic fallbacks.
4. **Local File Storage**: Files stored under `backend/data/uploads/<profile_id>/<uuid>.<ext>` with SHA-256 deduplication metadata and strict MIME/magic-byte validation.
5. **Single React + TypeScript Web App with Role-Based Portals**: Shared design system, auth context, and i18n (`en`, `te`), routing cleanly to `/patient/*`, `/clinician/*`, and `/admin/*`.
6. **Offline-First Android App**: Room database caches profiles, timeline records, and reminders; WorkManager manages a persistent upload queue with retry and conflict detection when the LAN backend is unreachable.
