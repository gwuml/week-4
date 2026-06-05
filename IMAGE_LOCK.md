# Image Lock

Core runtime images are intentionally centralized here so release builds can be audited. The current implementation uses local service builds for APEX-owned services and pins third-party package dependencies in lockfiles where available.

| Component | Source | Pin Status | Notes |
| --- | --- | --- | --- |
| apex services | local Dockerfiles | local source | No runtime network required after build. |
| MITRE ATT&CK Enterprise | offline fixture | pinned fixture | Minimal teaching fixture is bundled under `seeds/mitre_enterprise_min.json`. |
| postgres service | local stub in core | local source | The core scaffold uses a local health stub. Production mode can swap to a digest-pinned PostgreSQL image. |
| redis service | local stub in core | local source | The core scaffold uses a local health stub. Production mode can swap to a digest-pinned Redis image. |

Release gate: any non-local image added to Compose must be referenced by sha256 digest and recorded in this file.
