# APEX Range Red Team Demo Readiness Audit

Auditor role: senior red-team reviewer, principal engineer, instructional designer, product demo critic, QA lead.
Repository: `/Users/rmallarapu/dev/week-4`
Audit date: 2026-05-31
Method: commands run against the repo, source inspection, generated artifacts opened, and the running stack exercised on `http://localhost:8088`. README claims were not trusted; each claim was checked.

Environment note: Docker runs through colima or Lima with a virtiofs backend on this host. One finding below is rooted in that backend. It is flagged explicitly so the presenter can confirm behavior on the actual demo machine.

---

## 1. Executive Verdict

**Conditional Go.**

The system is safe, the live web platform is genuinely impressive and better than a notebook, the RBAC boundary holds under direct attack, and the authored teaching content (scenarios, seeds, question banks, session runbooks, reveal decks) is high quality and honest about what is a placeholder.

It is not yet a clean Go for a live executive and faculty audience because three named, headline deliverables are empty or stubbed, and the automation that claims to prove the attack paths never touches the running services:

1. The Range Validation Report (HTML, Markdown, PDF) is a content-free skeleton. Only section headers render. The PDF contains only a title.
2. The deck exports produced by `make decks` and `make teleprompter` are literal placeholders, not the real slides or presenter script.
3. The attack path replay, `make attack-check`, validates pre-seeded telemetry files and never invokes the vulnerable services. When the live services are invoked by hand they return HTTP 500 in this environment, and the automation hides that.

None of these are safety defects. All are credibility and accuracy defects that will be visible if an executive opens the report, an instructor exports a deck, or a faculty member asks to see a real exploit. Fix the items in section 9 and this moves to Go.

---

## 2. What Was Run and Verified

| Step | Command | Result |
|---|---|---|
| 1 | `make doctor` | pass, `doctor ok` |
| 2 | `make seed` | pass, prints `telemetry_events=23 graph_edges=15` (count is wrong, see F7) |
| 3 | `make validate PROFILE=core` | pass, `validation ok for profile=core` |
| 4 | `make attack-check PROFILE=core` | pass, writes `artifacts/attack_paths.json` (see F2, validates seeded files only) |
| 5 | `make logs-check PROFILE=core` | pass |
| 6 | `make test` | pass, 27 passed in 3.15s |
| 7 | `npm run typecheck` | pass, no errors |
| 8 | `npm run build` | pass, bundle 936 KB single chunk (vite warns over 500 KB) |
| 9 | `npm run ui-check` | pass, 7 Playwright tests |
| 10 | `make build PROFILE=core` | pass, 18 images built |
| 11 | `make up PROFILE=core` | pass, 18 containers healthy |
| 12 | `curl http://localhost:8088/health` | `{"status":"healthy","service":"edge-gateway"}` |
| 13 | `curl http://localhost:8088/api/health` | `{"status":"ok"}` |
| 14 | `make demo` | pass, all demo artifacts generated |

All gate commands exit zero. That green status is part of the problem: the gates do not exercise the live attack surface, so they pass even when live exploitation is broken.

---

## 3. Findings, Ordered by Severity

### F1. Range Validation Report is an empty shell. Severity: Critical (for an executive demo)

- File: `scripts/export_reports.py:62` to `:72`
- Evidence: `build_report()` computes real data (`graph_nodes`, `graph_edges`, `attack_events`, `noise_events`), but the HTML, Markdown, and PDF renderers discard all of it and emit only section headers.
- Opened artifact `artifacts/reports/range-validation-report.html`:
  ```html
  <!doctype html><html><body><h1>APEX Range Validation Report</h1><h2>Situation</h2><h2>Key Findings</h2><h2>Top Attack Paths</h2><h2>Crown Jewels at Risk</h2>...<h2>Appendix Evidence Timeline</h2></body></html>
  ```
  Every section is empty. The Markdown version is identical headers. The PDF (`range-validation-report.pdf`) contains only the text `APEX Range Validation Report`.
- This same empty file is copied into the audit evidence bundle at `artifacts/demo/evidence/range-validation-report.html` and `.pdf`.
- Why it matters: the README and `docs/DEMONSTRATION.md` present this as the exposure management report, the document an executive or board would read. If anyone clicks it during the demo, it is visibly blank under every heading. It also undermines the evidence bundle for audit and grading, because the headline report carries no findings, no attack paths, no crown jewels, and no controls.
- Concrete fix: render the real content. The data is already loaded. Populate Situation with the graph and telemetry counts, Top Attack Paths from `artifacts/attack_paths.json`, Crown Jewels and Root Causes from the scenario files, Detection Coverage and MITRE appendix from the seeded telemetry, and the Evidence Timeline from `generated/logs/loghub/events.jsonl`. At minimum, render the counts already present in the JSON so the document is not blank.

### F2. The attack path replay never touches the running services, so end-to-end is not proven. Severity: High

- File: `scripts/replay_attack.py:11` to `:47`
- Evidence: `replay()` reads `generated/logs/loghub/events.jsonl`, builds an index keyed by `(attack_path_id, action)`, and marks each scenario step `success` only when a matching pre-seeded event exists. It makes no network call. It does not start, query, or exploit any container. Proof: `make attack-check PROFILE=core` was run before `make up` and still passed and wrote `artifacts/attack_paths.json` with every step `success: true`.
- Related: the live services are real and implement the intentionally vulnerable, safely whitelisted endpoints (`services/web01/app.py` `POST /diag`, `GET /config`), but when invoked by hand from `studentbox` they return HTTP 500. See F3 for the cause.
- Additional weakness: even within the seeded check, success only requires that an event with a matching action exists. It never verifies the `replay.expect_substring` value declared in the scenario (for example `simulated-domain-backup`). So a step can be reported validated without the evidence content being confirmed.
- Why it matters: the demo report, the lesson site, and the web report all assert that P-A, P-B, and P-C are validated and replayed end to end. They are validated against authored data that the same seeding step produced. For a doctoral audience this is a meaningful overstatement. If a faculty member asks to see a path actually executed against the range, the current automation cannot show it, and the manual path 500s.
- Concrete fix: either add a real replay mode that drives the live services through `edge-gateway` or the internal network and asserts on real responses and freshly emitted telemetry, or relabel the current behavior honestly everywhere as a telemetry consistency check rather than an end-to-end attack proof. If keeping the seeded check, also assert `expect_substring` against the matched event evidence.

### F3. Live vulnerable endpoints return HTTP 500 because telemetry writes fail. Severity: High (environment dependent root cause)

- File: `services/web01/app.py:77` to `:81` (the `emit()` log writer), repeated pattern in every enterprise service that calls `emit()`.
- Evidence: from `studentbox`, `POST http://web01:8000/diag {"cmd":"id"}` returns HTTP 500. The web01 logs show:
  ```
  File "/app/app.py", line 78, in emit
    path.mkdir(parents=True, exist_ok=True)
  FileNotFoundError: [Errno 2] No such file or directory: '/logs/web01'
  ```
  Reproduced directly inside the container: `python3 -c "Path('/logs/web01').mkdir(parents=True, exist_ok=True)"` raises the same `FileNotFoundError`, even though `/logs` exists and is owned by the `apex` user.
- Root cause: `/logs` is a bind mount of the host `generated/logs` directory. On this host the mount is served by virtiofs under colima or Lima (`lima-... on /logs type virtiofs`). Inside the container the mount presents as empty (`ls /logs` shows nothing) while the host directory is fully populated, and creating a subdirectory under it fails with ENOENT. The host directory itself is writable. This is a virtiofs bind mount propagation problem specific to this Docker backend. It may not reproduce on Docker Desktop or a native Linux host.
- Why it matters two ways. First, the `/health` endpoint does not call `emit()`, so every container reports healthy while the actual attack endpoints crash. The green `docker compose ps` is misleading. Second, because F2 means the automation never calls these endpoints, this breakage is completely invisible to `make demo`, `make attack-check`, and the pre-class instructor checklist. A live hands-on exploitation moment would fail silently until someone tries it on stage.
- Concrete fix: confirm the behavior on the real presentation machine first. If the backend is colima or Lima, switch the affected mounts to a named volume or to gRPC FUSE, or seed the per-host log subdirectories into the image so `emit()` does not need to create them. Independently, harden `emit()` to create the directory defensively and to degrade to a warning rather than a 500 when the log path is not writable, so a logging mount problem never takes down the teaching endpoint.

### F4. Deck exports and teleprompter exports are placeholders, not the real materials. Severity: High

- File: `scripts/render_decks.py:1` to `:32` (module docstring: "Render deterministic placeholder deck exports")
- Evidence of the real source being good: `decks/session-01/index.html` is a genuine reveal.js deck with speaker notes, and `decks/session-01/teleprompter.md` is a detailed segment-by-segment presenter script.
- Evidence of the broken exports, opened from `artifacts/decks/`:
  - `session-01.pptx` is 36 bytes and contains the literal text `APEX deterministic deck placeholder`. It is not a valid PPTX file.
  - `session-01-teleprompter.html` is 108 bytes: `<h1>APEX Range session-01</h1><p>Presenter script placeholder.</p>`. It does not contain the real teleprompter script.
  - `session-01.pdf` contains only the title `APEX Range session-01`.
- `make teleprompter SESSION=01` points the instructor at `artifacts/decks/session-01-teleprompter.html`, which is the placeholder, not `decks/session-01/teleprompter.md`.
- Why it matters: an instructor who exports a deck to present from PowerPoint or PDF, or who runs `make teleprompter` to get the presenter script, receives empty placeholders. The good content exists but the documented export path throws it away.
- Concrete fix: render the reveal deck to PDF and PPTX from the real `index.html`, and have `make teleprompter` open or render the actual `decks/session-XX/teleprompter.md`. If full PPTX rendering is out of scope, at least have the teleprompter target serve the real Markdown so the presenter is not blocked.

### F5. All rendered diagrams are title-only stubs. Severity: Medium

- File: `scripts/render_diagrams.py:27` to `:60`
- Evidence: `svg_for()` returns a fixed dark rectangle with the title text only. Every SVG is 211 bytes. `artifacts/demo/evidence/attack-path-a.svg`:
  ```
  <svg ... width="960" height="540"><rect ... fill="#0A0E14"/><text x="40" y="80" ...>Attack Path P-A</text></svg>
  ```
  The PNGs are a shared 1x1 transparent pixel. This covers the architecture diagrams and the three attack path diagrams shipped in the evidence bundle.
- Mitigating detail: the Mermaid `.mmd` sources are real. `path_mermaid()` builds a correct node and edge chain per scenario. Nothing renders them to real images.
- Why it matters: the evidence bundle and any deck that references these diagrams show a title on a blank background instead of an attack graph. The only real attack graph visual in the system is the live Cytoscape view and the screenshots taken from it. For an audit or grading bundle, the path diagrams are not usable.
- Concrete fix: render the existing `.mmd` Mermaid sources to SVG and PNG with a Mermaid CLI or headless renderer, or capture the live graph view as the canonical path diagram. At minimum, embed the real Mermaid text so the diagram is reconstructable.

### F6. Grade report per-step maximum is a cumulative running total. Severity: Medium

- File: `scripts/grade_submission.py:26`
- Evidence: `item = {"id": expected["id"], "awarded": 0, "possible": possible}` stores the running cumulative `possible` rather than the points available for that single step. In `artifacts/reports/grade-report.json` the six P-A steps each award 20 but report possible as 20, 40, 60, 80, 100, 120. The final step reads `awarded 20, possible 120`, which looks like a near total miss.
- The grand totals are correct: `score 140`, `possible 160`, `percent 87.5`.
- Why it matters: if an instructor opens the per-step breakdown during a grading demonstration, the numbers look broken and will invite questions or erode trust in the auto grader, even though the overall score is right.
- Concrete fix: set the per-step possible to `score["step"] + score["telemetry_evidence"] + score["mitre_correct"]` for that step, and keep accumulating the separate `possible` total for the summary.

### F7. Seed telemetry count printed to the console is wrong. Severity: Low

- File: `scripts/seed.py` (the summary print), surfaced in `make seed` output and in the demo pipeline evidence stdout.
- Evidence: `make seed` prints `telemetry_events=23`, but `generated/logs/loghub/events.jsonl` contains 26 events (12 attack, 8 decoy, 6 noise), and the demo report correctly states 26. The console line and pipeline evidence understate the real count.
- Why it matters: small but visible inconsistency if anyone reads the terminal output next to the report during the demo.
- Concrete fix: compute the printed count from the same total the writer produces.

### F8. Malformed Authorization header returns 500 instead of 401. Severity: Low

- File: `services/apex-api/apex_api/auth.py:124` to `:127`, observed through `edge-gateway`.
- Evidence: a request carrying `Authorization: Bearer ` with an empty token returned HTTP 500 rather than a clean 401. A fully forged token (`Bearer abc.def.ghi`) correctly returns 401.
- Why it matters: minor robustness and a noisy 500 if a misconfigured client hits the API on stage. Not a security hole, since access is still denied.
- Concrete fix: treat an empty or unparseable bearer token as 401 in `get_principal` and `verify`.

### F9. IoT and OT edge type names are inconsistent across documents. Severity: Low

- Files: `artifacts/demo/demo-report.html` (uses `can_command`) versus `docs/IOT_OT_EXTENSION.md:42` (uses `can_send_command`).
- Why it matters: a faculty member comparing the two will notice the mismatch in a section that is explicitly about modeling rigor.
- Concrete fix: pick one vocabulary and use it in both places.

### F10. `make demo` does not require a live stack, so it can produce a report with no real UI. Severity: Low to Informational

- File: `scripts/demonstrate.py` (the screencast step is marked not required).
- Evidence: the pipeline runs doctor, seed, validate, attack-check, logs-check, diagrams, report, grade, decks, package, scoreboard, and the screencast. It does not run `make build` or `make up`. The screencast step is non fatal. So `make demo` reports success even if the gateway is down, in which case the gateway health block would be empty and no fresh screenshots would be taken.
- Why it matters: a presenter who runs only `make demo` without first bringing up the stack could believe the demo is ready while the live UI is not running.
- Concrete fix: have `demonstrate.py` fail loudly, or print a prominent warning, when gateway health is not reachable, and state the `make up` prerequisite in `docs/DEMONSTRATION.md` next to `make demo`.

---

## 4. Answers to the Audit Questions

- Does the demo prove all three implemented paths end to end? No. It proves that authored telemetry matches authored scenario steps. The live services are never driven by the automation, and a manual attempt returns 500 in this environment. See F2 and F3.
- Does telemetry support each claimed step? Within the seeded dataset, yes, the telemetry exists and is internally consistent and validation passes. It is authored, not produced by live exploitation, and `expect_substring` is not checked. See F2.
- Does the attack graph accurately reflect the paths? Yes in the live UI and in `artifacts/attack_paths.json`. The exported diagram images do not, because they are stubs. See F5.
- Does the UI feel better than a notebook? Yes, clearly. The HUD, the Cytoscape attack graph, the timeline replay, the telemetry explorer, and the control optimizer are real, polished, and screenshotted. This is a genuine strength.
- Can a student follow the lab instructions without hidden knowledge? Mostly. The documented workflow is analytical, reasoning over seeded telemetry in the UI plus the `apex` CLI, and that path works. The materials imply hands-on exploitation through the vulnerable services and `studentbox`, which currently 500s, and no lab step actually walks a student through executing an exploit. See F3.
- Can an instructor teach from the materials without improvising? Yes from the source materials. The session runbooks, question banks, and reveal decks are detailed and teachable. No if they rely on the exported decks, the exported teleprompter, or the validation report, which are placeholders or empty. See F1 and F4.
- Is the screencast useful, readable, and aligned with the lesson? Yes. `artifacts/demo/screencast.html` embeds a real 1.4 MB webm and nine real screenshots that match the lesson flow.
- Are the reports honest about implemented versus placeholder paths? Yes for the path scope. `demo-report.html` and `DEMONSTRATION.md` correctly label P-D, P-I, and P-E as placeholders. The dishonesty is not about scope, it is that the validation report and deck exports are empty while being presented as deliverables.
- Is the evidence bundle complete enough for audit and grading? Partially. It contains the grade report, attack paths JSON, and a validation HTML and PDF, but the validation report is blank and the path diagrams are stubs, so it is not sufficient for a rigorous audit.
- Is the IoT and OT extension safe, realistic, and useful? Yes as a conceptual extension. `docs/IOT_OT_EXTENSION.md` is explicitly framed as a safe simulated modeling extension with proposed node and edge types and a sample lesson. It ships no implementation and does not claim to.
- Is the automation repeatable from a clean checkout? The deterministic Python pipeline is repeatable and offline friendly, with vendored `node_modules`, `.venv`, and a vendored reveal.js. Caveats: this is not a git repository, so a true clean checkout could not be tested here; `artifacts/` and `generated/` ship pre-populated, which risks stale artifacts being mistaken for fresh ones; and the live stack depends on the Docker backend behavior in F3.
- Are there brittle assumptions, missing dependencies, port conflicts, or stale artifacts? The single published port 8088 is a standard conflict risk. Pre-generated artifacts in the tree are a staleness risk. The virtiofs mount behavior in F3 is the most brittle assumption.
- Are there security or safety gaps? No safety gaps found. The containment model is correct and verified. See section 6.

---

## 5. Confirmed Strengths

- Safety and containment are correct and were verified directly from the rendered compose config, not just from `doctor`. `studentbox` is not privileged, drops all capabilities, sets `no-new-privileges`, mounts only `workspace`, and sits only on `dmz`. No service mounts the Docker socket. No service is privileged. Only `edge-gateway` publishes a host port, 8088. Every enterprise network is `internal: true` except the edge network.
- RBAC was tested live and holds. A `team-1` student token received 403 on `/api/instructor/solution`, `/api/instructor/hints`, `/api/range/reset`, `/api/teams`, and on `/api/telemetry/events?team=team-2`, and 200 on its own team telemetry and the graph. A forged token received 401. An instructor token received 200 on the solution endpoint. The stated team scoping and instructor isolation are real.
- The live web platform is the centerpiece and it delivers. It is materially better than a notebook.
- Authored content quality is high: the scenario YAML files are rich (decoys, preconditions, expected graph edges, expected telemetry, MITRE, root cause, breaking control, scoring), the question banks carry cold call, discussion, checkpoint, and board defense items with expected reasoning, the session runbooks have timed agendas and demo cues, and the reveal decks have speaker notes.
- Placeholder honesty for optional profiles is good and repeated consistently.
- The em dash prohibition is enforced by `doctor` and currently passes.
- Test posture is solid: 27 backend tests, 7 Playwright UI tests, typecheck, and production build all pass.

---

## 6. Safety and Containment Verification Detail

Rendered from `docker compose -f compose.yml config`:

- `studentbox`: `privileged` not set, `cap_drop: [ALL]`, `security_opt: [no-new-privileges:true]`, single bind mount of `workspace` to `/workspace`, networks `[dmz]` only.
- Services mounting `docker.sock`: none.
- Privileged services: none.
- Published host ports: `edge-gateway` only, `0.0.0.0:8088->8088`.
- Network internal flags: `appnet`, `datanet`, `devnet`, `dmz`, `identity`, `mgmt` all internal, `edge_net` external as the published edge.

All hard safety constraints in the brief are satisfied.

---

## 7. Scores

| Dimension | Score (0 to 100) | Basis |
|---|---:|---|
| Demo readiness | 62 | Live UI and screencast are strong, but the validation report is empty, deck exports are stubs, and live exploitation 500s. Headline deliverables fail on open. |
| Student lab readiness | 70 | Documented analytical workflow and `apex` CLI work, RBAC works, but hands-on exploitation is broken and no lab step actually executes an exploit. |
| Teaching quality | 80 | Source runbooks, question banks, scenarios, and reveal decks are excellent. Exported decks and teleprompter are placeholders. |
| Safety | 96 | Containment fully verified, RBAC enforced live, no real malware or dumping, simulated proofs only. Minor 500 on malformed auth. |
| Automation reliability | 70 | Deterministic and repeatable, all gates green, but the gates mask live breakage, several render steps emit placeholders, and a count is wrong. |

---

## 8. Demo Day Risk Summary

The highest stage risk is not a crash. It is an executive or faculty member clicking the Range Validation Report or an exported deck and seeing a blank document, or asking to watch a real exploit and getting a 500. The live UI walkthrough and the screencast are safe ground. Drive the demo from the running UI and the screencast, and avoid opening the exported report and decks until F1 and F4 are fixed.

---

## 9. Required Fix Checklist Before Presenting

Blockers for an executive and faculty live demo:

- [ ] F1. Render real content into the Range Validation Report HTML, Markdown, and PDF. No blank sections.
- [ ] F4. Make `make decks` and `make teleprompter` produce the real slides and the real presenter script, or at minimum have `make teleprompter` serve `decks/session-XX/teleprompter.md`.
- [ ] F3. Confirm the `/logs` mount behavior on the actual demo machine. If the live attack endpoints 500, fix the mount or harden `emit()` so the endpoints do not crash on a logging error.
- [ ] F2. Either wire a real live replay that drives the services and asserts on fresh telemetry, or relabel the current check honestly as a telemetry consistency check everywhere it is called a validated end-to-end replay.

Strongly recommended before presenting:

- [ ] F5. Render the real Mermaid sources to the diagram SVG and PNG outputs used in the evidence bundle.
- [ ] F6. Fix the per-step possible value in the grade report.

Lower priority, fix when convenient:

- [ ] F7. Correct the seed telemetry count printed to the console.
- [ ] F8. Return 401 for an empty or unparseable bearer token.
- [ ] F9. Align IoT and OT edge type names across the report and the extension doc.
- [ ] F10. Make `make demo` warn or fail when the gateway is not reachable, and document the `make up` prerequisite.

---

## 10. Reproduction Notes

The stack was left running after the audit. To stop it:

```bash
make down
```

To reproduce the live exploitation failure in F3:

```bash
make up PROFILE=core
docker compose -f compose.yml exec -T web01 python3 -c "from pathlib import Path; Path('/logs/web01').mkdir(parents=True, exist_ok=True)"
```

To reproduce the empty report in F1:

```bash
make report
open artifacts/reports/range-validation-report.html
```

To reproduce the placeholder exports in F4:

```bash
make decks
cat artifacts/decks/session-01.pptx
cat artifacts/decks/session-01-teleprompter.html
```

---

## 11. Remediation Log

This section records the fixes applied after the audit and how each was verified.
All commands below were run and passed. The em dash prohibition was preserved
(`make doctor` scans authored files and passes).

### Part A: findings F1 through F10

- F1, empty validation report. `scripts/export_reports.py` now renders real content into every section of the HTML, Markdown, and PDF from the seeded graph, scenarios, controls, and telemetry. The PDF is a real multi page document. Risk analysis is scoped to the three implemented core paths so placeholder path stubs do not inflate the findings. Verified: `range-validation-report.html` carries 7 narrative paragraphs and 8 data tables, the PDF has 3 pages, no section is blank.
- F2, replay honesty and a real live mode. `scripts/replay_attack.py` default mode is now labeled `telemetry-contract` with an explicit note that it is not live exploitation. A new `--live` mode (`make attack-check-live`) drives the running services across the segmented network, pivoting from each hop's reachable source host, and asserts the real HTTP response and evidence substring. Verified: live mode reports `ok=True` for P-A, P-B, and P-C with HTTP 200 and the expected evidence present at every hop.
- F3, live endpoints no longer 500. `emit()` in all seven enterprise services is wrapped so a telemetry write failure degrades to a warning instead of a 500. The enterprise `/logs` mounts moved from a host bind to a named volume (`apex_runtime_logs`) so writes always succeed regardless of the Docker backend. Verified: from studentbox, `POST /diag {"cmd":"id"}` returns 200 with `uid=` output, and the full live replay passes.
- F4, real deck and teleprompter exports. `scripts/render_decks.py` now parses the real reveal deck and presenter script and exports a portable deck HTML, a real multi page slide PDF, and a teleprompter HTML containing the actual `teleprompter.md` script. The dishonest placeholder PPTX target was removed and stale PPTX files are cleaned. Verified: `session-01-teleprompter.html` contains the real script, the deck HTML has 7 real slides.
- F5, real diagrams. `scripts/render_diagrams.py` renders labeled vector SVGs of the real attack path and architecture graphs and a real raster PNG of the same layout with no browser dependency. Verified: `attack-path-a.svg` is 3.3 KB and contains the real node chain, the PNG is a valid 1280 by 540 image.
- F6, grade per step maximum. `scripts/grade_submission.py` sets each detail row possible value to that step's own maximum. Verified: per step possible is `[20, 20, 20, 20, 20, 20]`, totals remain `score=140 possible=160`.
- F7, telemetry count and duplicate writes. The root cause was a duplicate write of decoy events into the aggregate loghub stream in `write_telemetry`. Fixed so each event is written once. Verified: `make seed` prints 23 and the file has 23 unique lines.
- F8, malformed bearer token. `apex-api` returns 401 for an empty or unparseable token, and `edge-gateway` sanitizes forwarded header values and wraps the upstream call so it never 500s. Verified: a trailing space bearer token returns 401 through the gateway.
- F9, IoT and OT edge naming. The demonstration report now uses `can_send_command` to match `docs/IOT_OT_EXTENSION.md`.
- F10, demo gateway prerequisite. `scripts/demonstrate.py` prints a prominent warning when the gateway is unreachable and `docs/DEMONSTRATION.md` documents the `make up` prerequisite.

### Part B: website rebuild, F11

- A real aggregating endpoint `GET /api/ui/snapshot` was added to `apex-api`. It composes the graph, edges, telemetry, controls, crown jewels, teams, and validation from the seeded data and is scoped to the authenticated principal. Verified: returns 401 without a token, 200 for a student, and a student sees only their own team.
- The web client now authenticates. It stores a bearer token, calls `/api/auth/login` and `/api/auth/me`, sends the token on every request, and handles 401 by returning to a login screen. The silent mock data fallback was removed. Mock data survives only as an explicit fixture mode for the Playwright suite, never as a live fallback. Verified live in a browser: the site shows a login screen, a student login renders the HUD with real data, the Inspector shows the real highest risk edge and a real telemetry reference, and the Arena shows only the student's team.
- The production bundle is code split. The single 936 KB chunk became four chunks with the largest at 441 KB, under the warning limit.
- The monolithic `App.tsx` data and auth layer was extracted into a typed API client, an auth aware app shell, a login screen, and a fixture and live split. The deeper per screen file decomposition and a full visual redesign remain as a follow on.

### Verification summary

```
make doctor                  doctor ok
make seed                    telemetry_events=23 graph_edges=15
make validate PROFILE=core   validation ok
make attack-check            mode=telemetry-contract ok=True
make attack-check-live       mode=live ok=True (P-A, P-B, P-C all 200)
make test                    27 passed
npm run typecheck            no errors
npm run build                largest chunk 441 KB, no oversized chunk
npm run ui-check             7 passed
make demo                    real evidence bundle, telemetry 23, gateway reachable
curl /api/ui/snapshot        401 without token, 200 and team scoped with token
```
