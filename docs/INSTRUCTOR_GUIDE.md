# Instructor Guide

## Course Positioning

APEX Range is a doctoral cyber range for teaching attack paths, telemetry reconstruction, graph analytics, control optimization, and board communication. It is designed for 14 Saturday sessions and assumes a mix of lecture, live demo, lab, discussion, and assessed defense.

## Before Each Class

Run the operational checklist from the session runbook:

```bash
make doctor
make up PROFILE=core
make validate PROFILE=core
make attack-check PROFILE=core
make logs-check PROFILE=core
```

For optional modules, start the named profile before class. Cloud sessions require `PROFILE=cloud`. Kubernetes sessions require `PROFILE=k8s`. Identity depth requires the identity profile.

## Teaching Pattern

1. Frame the business risk first.
2. Demonstrate one graph edge and one telemetry event.
3. Ask a cold call question from the module bank.
4. Let students work the lab in teams.
5. Pause for a checkpoint question.
6. Grade the claim standard: edge, evidence, MITRE, root cause, control.
7. Close with residual risk.

## Mode Selection

- Mode L: default local teaching, shared platform, cooperative labs.
- Mode C Pattern A: shared enterprise with distinct personas, best for assigned paths.
- Mode C Pattern B: per team isolated replicas, best for open path hunt.
- Mode X: central assessment mode, cheat resistant, no solution or hint endpoints.

## Hints and Solutions

Use tiered hints sparingly. Tier 1 should unblock observation. Tier 2 should focus students on the right evidence source. Tier 3 may name the root cause but should still require proof. Do not expose instructor solution material in Mode X.

## Assessment

Auto grading checks path correctness, evidence references, MITRE mapping, decoy handling, controls, and residual risk. Instructor grading evaluates executive quality, argument depth, board response, and communication.
