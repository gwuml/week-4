# APEX Range

APEX Range is a Docker-first cyber range for teaching attack path analysis,
exposure management, telemetry reasoning, and control prioritization.

It runs a small synthetic enterprise on a local machine. Students explore
intentionally vulnerable local services, prove which crown jewels are reachable,
cite victim-side telemetry, classify decoys, and explain which controls break
the path.

APEX is a teaching system, not a penetration testing framework.

## Safety Boundary

All attack mechanics target intentionally vulnerable containers inside this
local range only.

APEX does not include:

- real malware
- real OS credential dumping
- public target scanning or exploitation
- destructive payloads
- stealth tooling or persistence implants
- privileged student containers
- Docker socket access from `studentbox`
- a universal router between enterprise networks

The simulated `dc01` proof uses a safe training token. It does not extract real
credentials.

## What You Get

- A segmented synthetic enterprise with `web01`, `app01`, `sql01`, `file01`,
  `dc01`, `gitea`, `ci01`, and `studentbox`.
- A browser workspace at `http://localhost:8088`.
- Three validated core attack paths:
  - `P-A`: public web to app to database to backup to identity proof.
  - `P-B`: source control to CI to app deployment to database reachability.
  - `P-C`: overbroad backup access to identity proof.
- Victim-side telemetry for every claimed edge.
- Decoys and dead ends that students must classify correctly.
- Instructor reports, grading helpers, decks, and demo artifacts.
- Reproducible validation commands for setup, paths, logs, UI, and reports.

## Requirements

Recommended:

- macOS or Linux
- Docker Engine with Docker Compose
- Python 3.12+
- Node.js 22+
- `make`

Windows Docker Desktop is not currently a primary test target. If you are not
using macOS or Linux, use a small Linux VM or cloud instance for class labs.

## Quick Start

Clone the repository, install dependencies, and create a local environment file:

```bash
cp .env.example .env
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
npm install
```

Start and validate the core range:

```bash
make doctor
make seed
make build
make up
make check-setup
```

Open the web UI:

```bash
open http://localhost:8088
```

On Linux, use your browser directly if `open` is unavailable:

```bash
xdg-open http://localhost:8088
```

## Default Profile

`PROFILE=core` is the default. You do not need to type it for normal use.

These are equivalent:

```bash
make up
make up PROFILE=core
```

Optional profile files exist for future or advanced modules:

- `compose.identity.yml`
- `compose.telemetry.yml`
- `compose.cloud.yml`
- `compose.k8s.yml`

Use `PROFILE=full` only when you intentionally want all optional profile files
included:

```bash
make build PROFILE=full
make up PROFILE=full
```

## Student Workflow

Use this sequence during a hands-on lab:

```bash
make up
make check-setup
make prove-path-a
make prove-path-b
make prove-path-c
```

Then open:

```text
http://localhost:8088
```

The manual walkthroughs explain each command, expected output, why the output is
vulnerable, and which evidence supports the path:

- [P-A manual walkthrough](docs/PATH_A_MANUAL_WALKTHROUGH.md): `studentbox -> web01 -> app01 -> sql01 -> file01 -> dc01`
- [P-B manual walkthrough](docs/PATH_B_MANUAL_WALKTHROUGH.md): `gitea -> ci01 -> app01 -> sql01`
- [P-C manual walkthrough](docs/PATH_C_MANUAL_WALKTHROUGH.md): `file01 -> dc01`

## Instructor Workflow

Generate the full teaching package:

```bash
make demo
```

This creates:

- `artifacts/demo/demo-report.html`
- `artifacts/demo/web-report.html`
- `artifacts/demo/lesson-site/index.html`
- `artifacts/demo/screencast.html`
- `artifacts/demo/apex-demo.webm`
- `artifacts/demo/evidence/`

Generate reports only:

```bash
make report
```

Render decks:

```bash
make decks
```

Open a session teleprompter:

```bash
make teleprompter SESSION=01
```

Package the student bundle:

```bash
make package-student
```

## Main Commands

| Command | Purpose |
| --- | --- |
| `make doctor` | Check host prerequisites and local readiness. |
| `make seed` | Generate deterministic lab data and telemetry fixtures. |
| `make build` | Build Docker images for the core range. |
| `make up` | Start the core range. |
| `make down` | Stop the range. |
| `make check-setup` | Audit containers, health, live paths, logs, and UI. |
| `make validate` | Validate scenario contracts and generated content. |
| `make attack-check` | Check the seeded telemetry contract for P-A, P-B, and P-C. |
| `make attack-check-live` | Drive the running services and prove live path reachability. |
| `make prove-path-a` | Explain and execute the P-A live proof. |
| `make prove-path-b` | Explain and execute the P-B live proof. |
| `make prove-path-c` | Explain and execute the P-C live proof. |
| `make logs-check` | Validate generated victim-side telemetry. |
| `make ui-check` | Run Playwright checks against the browser UI. |
| `make report` | Export HTML and machine-readable reports. |
| `make demo` | Build the full lecture/demo package. |
| `make test` | Run Python tests. |
| `make clean` | Remove generated state through the guarded reset script. |

Competition helpers:

| Command | Purpose |
| --- | --- |
| `make team-up TEAM=3 VARIANT=cohort-a` | Start a team-scoped range. |
| `make reset-team TEAM=3` | Reset one team range. |
| `make teams-status` | Show team range status. |
| `make competition-start FORMAT=open-hunt` | Start the competition scoreboard. |
| `make scoreboard` | Open scoreboard tooling. |
| `make converge` | Run scoreboard convergence. |
| `make grade SUBMISSION=artifacts/submissions/sample_submission_valid.json` | Grade a submission. |
| `make export-grades` | Export grading results. |

## Repository Structure

```text
.
├── compose.yml                  # Core Docker topology
├── compose.cloud.yml            # Optional cloud profile
├── compose.identity.yml         # Optional identity profile
├── compose.k8s.yml              # Optional Kubernetes profile
├── compose.telemetry.yml        # Optional telemetry profile
├── Makefile                     # Common lab, validation, demo, and grading commands
├── requirements.txt             # Python dependencies
├── package.json                 # Node workspace and Playwright commands
├── playwright.config.ts         # UI test configuration
├── competition/                 # APEX Path Hunt rules and formats
├── decks/                       # Reveal.js lecture decks and presenter notes
├── docs/                        # Architecture, safety, scenarios, guides, and walkthroughs
│   ├── ARCHITECTURE.md          # Network zones, host attachments, and segmentation truth
│   ├── SAFETY.md                # Safety model and forbidden mechanics
│   ├── SCENARIOS.md             # Scenario contract and path teaching notes
│   ├── STUDENT_GUIDE.md         # Student-facing lab guidance
│   ├── INSTRUCTOR_GUIDE.md      # Instructor operations and facilitation notes
│   ├── PATH_A_MANUAL_WALKTHROUGH.md
│   ├── PATH_B_MANUAL_WALKTHROUGH.md
│   └── PATH_C_MANUAL_WALKTHROUGH.md
├── instructor/                  # Expected graphs, grading references, and replay material
├── scenarios/                   # Declarative path definitions and JSON Schema
├── scripts/                     # Seeding, validation, replay, reporting, grading, demos
├── seeds/                       # Authored assets, credentials, controls, edges, users, teams
├── services/                    # Synthetic enterprise and platform services
│   ├── web01/                   # Public-facing vulnerable web service
│   ├── app01/                   # Internal application service
│   ├── sql01/                   # Metadata database service
│   ├── file01/                  # Backup share service
│   ├── dc01/                    # Simulated identity proof service
│   ├── gitea/                   # Source control service
│   ├── ci01/                    # CI runner service
│   ├── studentbox/              # Student workstation
│   ├── edge-gateway/            # Only published ingress, port 8088
│   ├── apex-ui/                 # Browser interface
│   ├── apex-api/                # Platform API
│   ├── graph-engine/            # Attack graph and control simulation
│   ├── scenario-engine/         # Scenario support services
│   ├── report-engine/           # Report rendering
│   ├── scoreboard/              # Competition scoreboard
│   └── loghub/                  # Telemetry collection
├── tests/                       # Backend, validation, system, and UI tests
├── generated/                   # Generated lab state, ignored except .gitkeep
├── artifacts/                   # Reports, screenshots, demos, coverage, ignored outputs
└── workspace/                   # Student workspace mount, ignored except .gitkeep
```

## Architecture Summary

The range is split into two planes:

- Platform plane: `edge-gateway`, `apex-ui`, `apex-api`, engines, reports,
  scoreboard, loghub, Postgres, and Redis.
- Synthetic enterprise plane: `studentbox`, `web01`, `app01`, `sql01`,
  `file01`, `dc01`, `gitea`, and `ci01`.

Only `edge-gateway` publishes a host port: `8088`.

Core networks:

| Network | CIDR | Purpose |
| --- | --- | --- |
| `edge_net` | `10.10.0.0/24` | Published ingress only. |
| `dmz` | `10.10.10.0/24` | Public-facing enterprise tier. |
| `appnet` | `10.10.20.0/24` | Internal application tier. |
| `datanet` | `10.10.30.0/24` | Database and file tier. |
| `identity` | `10.10.40.0/24` | Simulated identity tier. |
| `devnet` | `10.10.50.0/24` | Repository and CI tier. |
| `mgmt` | `10.10.60.0/24` | Platform services and loghub. |

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for host attachments and the
segmentation truth table.

## Generated Files

The following directories are local outputs and are intentionally ignored by
Git:

- `artifacts/`
- `generated/`
- `workspace/`
- `.venv/`
- `node_modules/`

Do not commit `.env`, generated reports, local screenshots, package installs, or
runtime logs.

## Troubleshooting

If Docker reports overlapping networks, stop old lab stacks first:

```bash
docker compose -f compose.yml down
docker network ls | grep -E 'week-4|bwtr-local-lab'
```

If a previous Breakwater wrapper stack is still running, stop it from that
repository before starting this range.

If `jq` is missing inside containers:

```bash
make build
make up
docker compose -f compose.yml exec -T studentbox jq --version
```

If the UI is not reachable:

```bash
make up
docker compose -f compose.yml ps
docker compose -f compose.yml logs edge-gateway --tail=100
```

## Public Use Notice

This repository is designed for classroom, demo, and research use on systems you
own or are authorized to operate. Do not point these tools at third-party
systems. Do not copy the intentionally vulnerable service patterns into
production applications.

## License

See [LICENSE](LICENSE).
