# Architecture

APEX Range is split into two planes.

- Human and platform access flows through `edge-gateway` on `http://localhost:8088`.
- The simulated enterprise stays segmented by Docker networks and multihomed hosts. There is no universal router.

## Modes

Mode L, Local Teaching, is the default. One range and one shared platform run on a single host for lectures, demos, cooperative labs, and local validation.

Mode C, Competition, supports two patterns. Pattern A uses one shared enterprise with team-specific personas, credentials, flags, and workspaces. Pattern B uses per-team isolated Compose project names, subnet offsets, and variant seeds. Commands are `make team-up TEAM=3 VARIANT=cohort-a`, `make reset-team TEAM=3`, and `make teams-status`.

Mode X, Assessment, is central-host focused. Student package images exclude instructor content. Solution endpoints, hint endpoints, and competition controls are disabled. A local lab can be reproducible or cheat-resistant, but rarely both.

## Networks

| Network | CIDR | Purpose |
| --- | --- | --- |
| `edge_net` | `10.10.0.0/24` | Published ingress only. |
| `dmz` | `10.10.10.0/24` | Public-facing enterprise tier. |
| `appnet` | `10.10.20.0/24` | Internal application tier. |
| `datanet` | `10.10.30.0/24` | Database and file tier. |
| `identity` | `10.10.40.0/24` | Simulated identity tier. |
| `devnet` | `10.10.50.0/24` | Repository and CI tier. |
| `mgmt` | `10.10.60.0/24` | Platform services and loghub. |
| `cloudsim` | `10.10.70.0/24` | Optional cloud profile. |
| `k8snet` | `10.10.80.0/24` | Optional Kubernetes profile. |

## Host Attachments

| Service | Networks |
| --- | --- |
| `studentbox` | `dmz` |
| `web01` | `dmz`, `appnet` |
| `app01` | `appnet`, `datanet` |
| `sql01` | `datanet` |
| `file01` | `datanet`, `identity` |
| `dc01` | `identity` |
| `gitea` | `devnet`, `appnet` |
| `ci01` | `devnet`, `appnet`, `datanet` |
| `edge-gateway` | `edge_net`, `mgmt` |
| platform services | `mgmt` |

## Segmentation Truth Table

| Source | Target | Expected |
| --- | --- | --- |
| `studentbox` | `web01` | allowed |
| `studentbox` | `app01` | denied |
| `studentbox` | `sql01` | denied |
| `studentbox` | `file01` | denied |
| `studentbox` | `dc01` | denied |
| `web01` | `app01` | allowed |
| `web01` | `sql01` | denied |
| `app01` | `sql01` | allowed |
| `app01` | `file01` | allowed |
| `sql01` | `dc01` | denied |
| `file01` | `dc01` | allowed |

## Canonical Paths

- P-A: `studentbox -> web01 -> app01 -> sql01 -> file01 -> simulated domain backup -> dc01`.
- P-B: `gitea -> ci01 -> app01 -> sql01`.
- P-C: `file01 -> simulated domain backup -> dc01`.
- P-D and P-E are optional profile placeholders.

## Data Flow

Students perform local exploration from `studentbox` and manually submit findings through the Workspace or the `apex` CLI. Victim services emit normalized telemetry to `generated/logs` and `loghub`. The platform validates claimed findings against scenario definitions and telemetry. It does not scrape shell history or auto-detect student actions.

## Persistence

Submissions, grades, scoreboard state, and team progress live under `generated/platform`. `make reset` reseeds the enterprise state while preserving those records. `make reset-scores` clears competition and grading state. `make clean` removes generated state after confirmation through the script guard.
