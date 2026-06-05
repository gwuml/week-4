# APEX Range Agent Manual

This file is the operating guide for contributors and automation.

## Build Order

1. Phase 0: scaffold the repository, contracts, Makefile, Compose topology, schemas, diagrams, and teaching templates.
2. Phase 1: core infrastructure, deterministic seed data, auth, RBAC, basic UI, and validation.
3. Phase 2: P-A, P-B, P-C mechanics, telemetry, replay, and logs checks.
4. Phase 3: graph engine, attack graph UI, timeline replay, MITRE mapping, and control optimization.
5. Phase 4: reporting, grading, submissions, and instructor console.
6. Stop for human red-team review before teaching expansion.

## Frozen Rules

- Do not use em dashes in authored prose, comments, UI copy, slides, reports, or docs.
- Only `edge-gateway` publishes a host port, `8088`.
- `studentbox` has no Docker socket, no privilege, and only the workspace mount.
- Do not add a universal router between enterprise networks.
- Scenarios drive path logic. Do not hardcode attack paths into API handlers.
- Risk scoring uses authored values from seeds and deterministic formulas.
- Student API access is team-scoped and never reaches instructor solutions, hints, resets, or other teams.

## Local Checks

```bash
make doctor
make seed
make validate PROFILE=core
make attack-check PROFILE=core
make logs-check PROFILE=core
make test
```

## Safety Boundary

Allowed mechanics are local command injection in intentionally vulnerable endpoints, exposed config files, reused simulated credentials, leaked tokens, overbroad local permissions, unsafe local APIs, and simulated domain backup proof.

Forbidden mechanics are real malware, real OS credential dumping, destructive payloads, public target exploitation, stealth tooling, persistence implants, and Docker socket access from student containers.
