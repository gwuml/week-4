# Session 14: Capstone Board Defense and The Convergence

Modules: Module 16: Executive Briefing.

Required profile: `cloud, k8s`. Core demos still use `PROFILE=core` unless this session names an optional profile.

## Objectives

- Explain the session topic through attack path reachability and crown jewel risk.
- Build or critique at least one path edge using evidence, MITRE mapping, root cause, and control logic.
- Separate validated findings from assumptions, decoys, and noisy telemetry.
- Produce an assessment artifact suitable for auto grading or board review.

## Pre-Class Instructor Checklist

```bash
make doctor
make up PROFILE=core
make validate PROFILE=core
make attack-check PROFILE=core
make logs-check PROFILE=core
```

If this session uses an optional profile, also run `make up PROFILE=cloud, k8s` and `make validate PROFILE=cloud, k8s` before students arrive.

## Timed Agenda, 4 Hour Saturday Block

| Time | Segment | Instructor Action | Student Output |
|---:|---|---|---|
| 00:00 | Opening frame | State the crown jewel and the path question for the day | One written risk hypothesis |
| 00:15 | Lecture block | Teach the module concepts and accepted evidence standard | Annotated notes |
| 00:45 | Live demo | Open Arena. Run make converge and use the merged graph for board questions. | Observed node, edge, evidence, and root cause |
| 01:15 | Break | Keep Arena or Attack Graph visible | None |
| 01:25 | Guided lab | Teams reproduce the demonstrated reasoning without copying the instructor wording | Draft Workspace path |
| 02:25 | Checkpoint | Ask prompts from question-banks/module-16.yml | Team response with uncertainty note |
| 02:45 | Independent lab | Teams extend or harden their claim with telemetry and control simulation | Submitted step or path |
| 03:35 | Discussion | Compare one strong claim and one rejected dead end | Corrected finding |
| 03:55 | Wrap | Assign homework and preview next session | Homework plan |

## Demo Cues

- Open `Arena` from the APEX HUD left rail.
- Select paths: P-A, P-B, P-C, P-D, P-E.
- Narrate the path as studentbox to web01 to app01 to sql01 to file01 to simulated domain backup to dc01, gitea to ci01 to app01 to sql01, file01 to simulated domain backup to dc01, cloud bucket to access key to secret to deploy token to app01 to sql01, public pod to service account token to k8s secret to sql01.
- Point to the exact edge type before discussing technique names.
- Open the right inspector and read the evidence reference aloud.
- Ask: what does this event prove, and what does it not prove?

## Lab Tasks

- Identify the relevant hosts, services, identities, credentials, or tokens for the session.
- Submit at least one Workspace claim with evidence reference, MITRE technique, root cause, and control.
- Classify one decoy or dead end if present in the scenario view.
- Export a short evidence note for instructor review.

## Homework

- Refine the session claim into a board ready paragraph.
- Add one alternate control and compare residual risk.
- Prepare one question for the next session that challenges an assumption in your own work.

## Assessment Touchpoint

The instructor checks one submitted claim for edge correctness, evidence quality, MITRE mapping, root cause depth, and control tradeoff. Use the rubric categories in `docs/RUBRIC.md`.

## Teleprompter Cue

Use `decks/session-14/teleprompter.md`. Pause at the checkpoint slide and ask one cold call plus one board defense style question from question-banks/module-16.yml.
