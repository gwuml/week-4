# Scenario Teaching Notes

## Scenario Contract

Every scenario is declared in `scenarios/*.yaml`. Scenario files define path ID, persona, entry, crown jewel, preconditions, steps, replay proof, expected telemetry, expected graph edges, scoring, decoys, and crown jewel value. Adding a path is a YAML and seed data change, not hardcoded logic.

## Core Paths

`P-A` teaches public exposure, controlled command injection, plaintext reused service credential, credential reuse, database overreach, backup exposure, and simulated domain proof on `dc01`.

`P-B` teaches source code secret leakage, weak developer credentials, CI/CD trust sprawl, and deploy token overprivilege.

`P-C` teaches insider start, overbroad file permissions, backup governance failure, and crown jewel exposure without a classic exploit.

## Optional Paths

`P-D` teaches cloud bucket exposure, access keys, secrets, deploy tokens, and application reachability. It requires the cloud profile.

`P-E` teaches public pod exposure, service account token handling, Kubernetes secret exposure, and data reachability. It requires the k8s profile.

## Decoys

Mandatory decoys include a fake admin panel, expired token, patched endpoint, fake DB credential, honeytoken document, noisy irrelevant service, and dead end service account. Students earn credit when they correctly classify a decoy as a dead end and explain the evidence.

## Evidence Principle

Replay proves scenario viability server side. Student submissions must still cite telemetry and explain the edge. A successful command or readable artifact is not enough unless the platform evidence supports the claim.
