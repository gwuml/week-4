# Validation

Validation is deterministic and file-backed for local repeatability.

## Gates

- `make doctor` checks host tools, directory layout, and safe defaults.
- `make seed` writes deterministic users, credentials, logs, expected graphs, and sample submissions.
- `make validate PROFILE=core` checks schemas, topology contracts, auth fixtures, graph contracts, and telemetry shape.
- `make attack-check PROFILE=core` replays P-A, P-B, and P-C using scenario YAML and writes `artifacts/attack_paths.json`.
- `make logs-check PROFILE=core` verifies required telemetry is present and that benign noise exists.
- `make ui-check` runs Playwright smoke tests.

## Risk Formula

Each authored edge has `likelihood`, `impact`, `exposure_factor`, and `detectability_modifier`.

`risk_score = likelihood * impact * exposure_factor * detectability_modifier`

Path risk uses product of normalized edge likelihoods, maximum impact, mean exposure factor, and mean detectability modifier:

`path_risk = product(likelihood / 5) * max(impact) * mean(exposure_factor) * mean(detectability_modifier) * 25`

Control simulation removes edges listed in `removes_edges`, recomputes crown-jewel reachability, recalculates residual risk, and ranks controls by risk reduction per dollar.

## Scenario Validation

Every `scenarios/*.yaml` file is checked against `scenarios/schema.json`. Adding a path means adding YAML plus seed data. Replay and scoring consume that YAML.

## Telemetry Validation

Telemetry lines are JSON objects with:

`event_id, timestamp, run_id, variant, host, service, event_type, actor, source, target, action, result, attack_path_id, mitre, message, evidence_ref`

Noise events are marked internally with `attack_path_id: noise` so grading can measure signal in noise without exposing answer logic to students.
