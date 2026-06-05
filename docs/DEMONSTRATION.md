# Demonstration Automation

The lecture demonstration is automated by `make demo`.

## Prerequisite

Bring the stack up before running the demo so the live UI screenshots and the
screencast are captured against a running platform:

```bash
make build PROFILE=core
make up PROFILE=core
make demo
```

If the gateway at `http://localhost:8088` is not reachable, `make demo` still
produces the deterministic reports but prints a prominent warning and the live
screencast and screenshots will be missing or stale.

## Outputs

- `artifacts/demo/demo-report.html`: instructor-facing report with pipeline evidence, path status, learning assessment, and IoT OT extension notes.
- `artifacts/demo/web-report.html`: browser-ready report version.
- `artifacts/demo/lesson-site/index.html`: static lesson website for teaching attack graph thinking.
- `artifacts/demo/screencast.html`: screencast landing page with video and key frames.
- `artifacts/demo/apex-demo.webm`: recorded walkthrough of the APEX HUD.
- `artifacts/demo/evidence/`: copied validation evidence, path graphs, reports, and grading data.

## Pipeline

`make demo` runs:

1. `make doctor`
2. `make seed`
3. `make validate PROFILE=core`
4. `make attack-check PROFILE=core`
5. `make logs-check PROFILE=core`
6. Diagram rendering
7. Report export
8. Sample grading
9. Deck export
10. Student package export
11. Scoreboard setup
12. Playwright screencast recording

## Student Demonstration

Students can reproduce the core workflow:

```bash
cp .env.example .env
make doctor
make seed
make build PROFILE=core
make up PROFILE=core
make validate PROFILE=core
make attack-check PROFILE=core
make logs-check PROFILE=core
make report
make grade SUBMISSION=artifacts/submissions/sample_submission_valid.json
```

Then open `http://localhost:8088` and use Mission Brief, Attack Graph, Timeline Replay, Telemetry Explorer, Control Optimizer, Student Workspace, and Arena.

## Honest Scope

The demonstration validates three implemented core paths: P-A, P-B, and P-C. The cloud, Kubernetes, and identity paths are declared placeholders until their optional profiles have service mechanics, telemetry, replay, graph data, and tests.
