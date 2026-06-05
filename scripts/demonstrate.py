#!/usr/bin/env python3
"""Generate an end-to-end APEX Range lecture demonstration package."""

from __future__ import annotations

import argparse
import html
import json
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from apexlib import ARTIFACT_DIR, GENERATED_DIR, ROOT, load_data, read_jsonl, write_data


DEMO_DIR = ARTIFACT_DIR / "demo"
SITE_DIR = DEMO_DIR / "lesson-site"


def run_step(name: str, command: list[str], required: bool = True) -> dict[str, Any]:
    started = time.time()
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    record = {
        "name": name,
        "command": " ".join(command),
        "returncode": result.returncode,
        "seconds": round(time.time() - started, 2),
        "stdout": result.stdout[-4000:],
        "stderr": result.stderr[-4000:],
        "required": required,
    }
    if required and result.returncode != 0:
        raise RuntimeError(f"{name} failed with code {result.returncode}\n{result.stdout}\n{result.stderr}")
    return record


def gateway_health(url: str) -> dict[str, Any]:
    checks = {}
    for path in ["/health", "/api/health"]:
        target = f"{url.rstrip('/')}{path}"
        try:
            with urllib.request.urlopen(target, timeout=3) as response:
                checks[path] = {"ok": True, "status": response.status, "body": response.read().decode("utf-8")[:200]}
        except (OSError, urllib.error.URLError) as exc:
            checks[path] = {"ok": False, "error": str(exc)}
    return checks


def load_summary(gateway_url: str, steps: list[dict[str, Any]]) -> dict[str, Any]:
    attack_paths = load_data(ARTIFACT_DIR / "attack_paths.json")
    graph = load_data(ROOT / "instructor" / "expected-graphs" / "core.json")
    validation = load_data(ARTIFACT_DIR / "reports" / "validation.json") if (ARTIFACT_DIR / "reports" / "validation.json").exists() else {}
    grade = load_data(ARTIFACT_DIR / "reports" / "grade-report.json") if (ARTIFACT_DIR / "reports" / "grade-report.json").exists() else {}
    events = read_jsonl(GENERATED_DIR / "logs" / "loghub" / "events.jsonl")
    scenarios = [load_data(path) for path in sorted((ROOT / "scenarios").glob("*.yaml"))]
    core = [scenario for scenario in scenarios if scenario["profile"] == "core"]
    optional = [scenario for scenario in scenarios if scenario["profile"] != "core"]
    return {
        "title": "APEX Range Attack Graph Lecture Demonstration",
        "gateway_url": gateway_url,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "pipeline_steps": steps,
        "gateway_health": gateway_health(gateway_url),
        "implemented_core_paths": [
            {
                "path_id": path["path_id"],
                "scenario_id": path["scenario_id"],
                "success": path["success"],
                "step_count": len(path["steps"]),
            }
            for path in attack_paths["paths"]
        ],
        "declared_scenarios": len(scenarios),
        "core_scenarios": len(core),
        "optional_placeholders": [{"id": item["id"], "path_id": item["path_id"], "profile": item["profile"]} for item in optional],
        "graph": {"nodes": len(graph["nodes"]), "edges": len(graph["edges"])},
        "telemetry": {
            "events": len(events),
            "attack": len([event for event in events if event.get("event_class") == "attack"]),
            "noise": len([event for event in events if event.get("event_class") == "noise"]),
            "decoy": len([event for event in events if event.get("event_class") == "decoy"]),
        },
        "validation": validation,
        "grade": grade,
        "artifacts": {
            "range_report": "artifacts/reports/range-validation-report.html",
            "attack_paths": "artifacts/attack_paths.json",
            "grade_report": "artifacts/reports/grade-report.json",
            "lesson_site": "artifacts/demo/lesson-site/index.html",
            "demo_report": "artifacts/demo/demo-report.html",
            "web_report": "artifacts/demo/web-report.html",
            "screencast": "artifacts/demo/screencast.html",
        },
    }


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def cards(items: list[dict[str, Any]]) -> str:
    return "".join(
        f"<article class=\"card\"><strong>{esc(item['path_id'])}</strong><span>{esc(item['scenario_id'])}</span><p>{esc(item['step_count'])} validated steps. Success: {esc(item['success'])}</p></article>"
        for item in items
    )


def write_demo_report(summary: dict[str, Any]) -> None:
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    css = """
    :root{color-scheme:dark;--canvas:#0A0E14;--panel:#0D131C;--elev:#121A26;--text:#E6EDF3;--muted:#98AABD;--cyan:#27D3C3;--amber:#FFB020;--red:#FF5C5C;--violet:#D85CFF;--green:#4DDBA2}
    body{margin:0;background:var(--canvas);color:var(--text);font-family:Inter,Arial,sans-serif}
    header{padding:42px 48px 24px;border-bottom:1px solid #1D2938;background:linear-gradient(180deg,#121A26,#0A0E14)}
    main{padding:24px 48px 60px;max-width:1280px;margin:0 auto}
    h1{font-size:40px;margin:0 0 10px}h2{margin:0 0 14px;font-size:24px}p,li{color:var(--muted);line-height:1.55}
    .pill{display:inline-flex;padding:6px 10px;border:1px solid #244556;color:var(--cyan);background:#0C2028;font-weight:700;font-size:12px;text-transform:uppercase}
    .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:16px}.card,.panel{background:var(--panel);border:1px solid #1D2938;padding:18px}
    .metric strong{display:block;font-size:32px;color:var(--cyan)}.card strong{display:block;color:var(--green);font-size:24px}.card span{color:var(--violet);font-weight:700}
    table{width:100%;border-collapse:collapse;background:var(--panel)}td,th{border-bottom:1px solid #1D2938;padding:10px;text-align:left}th{color:var(--cyan)}
    code{font-family:'JetBrains Mono',monospace;color:#BFEFFF}.ok{color:var(--green)}.warn{color:var(--amber)}
    a{color:var(--cyan)}
    """
    path_rows = cards(summary["implemented_core_paths"])
    command_rows = "".join(
        f"<tr><td><code>{esc(step['command'])}</code></td><td>{esc(step['returncode'])}</td><td>{esc(step['seconds'])}s</td></tr>"
        for step in summary["pipeline_steps"]
    )
    optional_rows = "".join(
        f"<tr><td>{esc(item['path_id'])}</td><td>{esc(item['id'])}</td><td>{esc(item['profile'])}</td><td>Placeholder profile path</td></tr>"
        for item in summary["optional_placeholders"]
    )
    body = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(summary['title'])}</title><style>{css}</style></head>
<body>
<header><span class="pill">World class lecture automation</span><h1>{esc(summary['title'])}</h1><p>One command generates validation evidence, attack path replay, graph artifacts, student workflow guidance, grading output, a screencast, and a teachable web lesson.</p></header>
<main>
<section class="grid">
  <div class="panel metric"><span>Core paths</span><strong>{esc(summary['core_scenarios'])}</strong><p>P-A, P-B, and P-C are implemented and replayed.</p></div>
  <div class="panel metric"><span>Graph</span><strong>{esc(summary['graph']['nodes'])}/{esc(summary['graph']['edges'])}</strong><p>Nodes and edges in the deterministic attack graph.</p></div>
  <div class="panel metric"><span>Telemetry</span><strong>{esc(summary['telemetry']['events'])}</strong><p>{esc(summary['telemetry']['attack'])} attack, {esc(summary['telemetry']['noise'])} noise, {esc(summary['telemetry']['decoy'])} decoy events.</p></div>
  <div class="panel metric"><span>Sample grade</span><strong>{esc(summary['grade'].get('percent', 'n/a'))}%</strong><p>Auto-graded structured submission.</p></div>
</section>
<section><h2>Validated Core Paths</h2><div class="grid">{path_rows}</div></section>
<section><h2>Student End-to-End Demonstration</h2>
<ol>
<li>Clone or open the repo, then run <code>cp .env.example .env</code>.</li>
<li>Run <code>make doctor</code> and fix host readiness issues.</li>
<li>Run <code>make seed</code> to create deterministic users, credentials, graph data, and telemetry.</li>
<li>Run <code>make build PROFILE=core</code> and <code>make up PROFILE=core</code>.</li>
<li>Open <a href="{esc(summary['gateway_url'])}">{esc(summary['gateway_url'])}</a> and use Mission Brief, Attack Graph, Timeline Replay, Telemetry Explorer, Control Optimizer, and Student Workspace.</li>
<li>Run <code>make attack-check PROFILE=core</code> to safely replay all three implemented paths.</li>
<li>Run <code>make logs-check PROFILE=core</code> to prove the expected telemetry exists with benign noise.</li>
<li>Run <code>make report</code> and <code>make grade SUBMISSION=artifacts/submissions/sample_submission_valid.json</code>.</li>
</ol>
</section>
<section><h2>Optional Profile Honesty</h2><p>The remaining declared paths are placeholders until the cloud, k8s, and identity profiles are implemented with services, telemetry, replay, graph data, and tests.</p><table><thead><tr><th>Path</th><th>Scenario</th><th>Profile</th><th>Status</th></tr></thead><tbody>{optional_rows}</tbody></table></section>
<section><h2>Learning Assessment</h2>
<p>This range teaches attack graph reasoning rather than tool execution. Students must connect reachability, credentials, telemetry, MITRE technique mapping, business impact, controls, and residual risk. The current core is strong for exposure-management fundamentals. It should not be presented as a full cloud, k8s, or identity range until those profiles are built and tested.</p>
</section>
<section><h2>IoT and OT Extension</h2>
<p>The same graph model can represent PLCs, HMIs, engineering workstations, historians, jump hosts, IoT gateways, firmware update services, and cloud device-management planes. A safe teaching extension should simulate protocols and logs, not attack real controllers. Useful node types include device, firmware, gateway, sensor, actuator, control_server, historian, and safety_system. Useful edge types include can_send_command, can_update_firmware, can_bridge_zone, can_read_telemetry, can_change_setpoint, and mitigated_by.</p>
</section>
<section><h2>Pipeline Evidence</h2><table><thead><tr><th>Command</th><th>Exit</th><th>Time</th></tr></thead><tbody>{command_rows}</tbody></table></section>
</main></body></html>"""
    (DEMO_DIR / "demo-report.html").write_text(body, encoding="utf-8")
    (DEMO_DIR / "web-report.html").write_text(body.replace("APEX Range Attack Graph Lecture Demonstration", "APEX Range Web Report"), encoding="utf-8")


def write_lesson_site(summary: dict[str, Any]) -> None:
    SITE_DIR.mkdir(parents=True, exist_ok=True)
    css = """
    body{margin:0;background:#0A0E14;color:#E6EDF3;font-family:Inter,Arial,sans-serif}
    nav{position:sticky;top:0;background:#0D131C;border-bottom:1px solid #1D2938;padding:12px 28px;display:flex;gap:14px;z-index:5}
    nav a{color:#27D3C3;text-decoration:none;font-weight:700}section{min-height:72vh;padding:56px 8vw;border-bottom:1px solid #1D2938}
    h1{font-size:48px;margin:0 0 12px}h2{font-size:32px;margin:0 0 12px}p,li{max-width:900px;color:#A7B8CA;line-height:1.6}
    .cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px;margin-top:20px}.card{background:#0D131C;border:1px solid #1D2938;padding:18px}
    .card strong{color:#D85CFF;font-size:24px}.step{font-family:'JetBrains Mono',monospace;color:#E6EDF3;background:#121A26;border-left:3px solid #27D3C3;padding:12px;margin:10px 0}
    .callout{background:#121A26;border:1px solid #244556;padding:18px;margin-top:20px}
    """
    path_cards = "".join(
        f"<article class=\"card\"><strong>{esc(path['path_id'])}</strong><p>{esc(path['scenario_id'])}: {esc(path['step_count'])} replayed steps.</p></article>"
        for path in summary["implemented_core_paths"]
    )
    html_text = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>APEX Attack Graph Lesson</title><style>{css}</style></head>
<body>
<nav><a href="#brief">Brief</a><a href="#build">Build</a><a href="#paths">Paths</a><a href="#evidence">Evidence</a><a href="#controls">Controls</a><a href="#iotot">IoT OT</a></nav>
<section id="brief"><h1>Attack Graphs Are Exposure Stories</h1><p>APEX Range teaches students to explain why a crown jewel is reachable, what telemetry proves it, what root cause created the path, and which controls change the graph.</p><div class="callout">Instructor cue: do not start with a tool. Start with the business question: what can reach payroll records and why?</div></section>
<section id="build"><h2>Build and Start</h2><div class="step">cp .env.example .env</div><div class="step">make doctor</div><div class="step">make seed</div><div class="step">make build PROFILE=core</div><div class="step">make up PROFILE=core</div><p>Students open {esc(summary['gateway_url'])} and work through the platform screens rather than a notebook.</p></section>
<section id="paths"><h2>Three Implemented Core Paths</h2><div class="cards">{path_cards}</div><p>Each path has declared steps, replay expectations, telemetry requirements, graph edges, MITRE tags, root causes, controls, and scoring weights.</p></section>
<section id="evidence"><h2>Evidence-Based Validation</h2><p>Run <code>make attack-check PROFILE=core</code> and <code>make logs-check PROFILE=core</code>. The system validates the path and then proves that the expected victim-side telemetry exists.</p></section>
<section id="controls"><h2>Controls Change the Graph</h2><p>Use the Control Optimizer to remove edges and recompute residual risk. The teaching point is that defense optimizes graph structure, not isolated alerts.</p></section>
<section id="iotot"><h2>Connecting to IoT and OT</h2><p>IoT and OT can be modeled as graph extensions. Add simulated devices, gateways, engineering stations, historians, firmware services, trust zones, and safety constraints. Keep exploitation simulated and local. Teach blast radius, unsafe trust, remote maintenance exposure, weak firmware governance, and monitoring gaps.</p></section>
</body></html>"""
    (SITE_DIR / "index.html").write_text(html_text, encoding="utf-8")


def copy_artifact_links() -> None:
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    sources = [
        ARTIFACT_DIR / "attack_paths.json",
        ARTIFACT_DIR / "reports" / "range-validation-report.html",
        ARTIFACT_DIR / "reports" / "range-validation-report.pdf",
        ARTIFACT_DIR / "reports" / "grade-report.json",
        ARTIFACT_DIR / "diagrams" / "attack-path-a.svg",
        ARTIFACT_DIR / "diagrams" / "attack-path-b.svg",
        ARTIFACT_DIR / "diagrams" / "attack-path-c.svg",
    ]
    bundle = DEMO_DIR / "evidence"
    bundle.mkdir(parents=True, exist_ok=True)
    for source in sources:
        if source.exists():
            shutil.copy2(source, bundle / source.name)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gateway-url", default="http://localhost:8088")
    parser.add_argument("--with-screencast", action="store_true")
    parser.add_argument("--skip-screencast", action="store_true")
    args = parser.parse_args()
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    py = sys.executable
    steps = []
    pipeline = [
        ("doctor", [py, "scripts/doctor.py"], True),
        ("seed", [py, "scripts/seed.py"], True),
        ("validate", [py, "scripts/validate.py", "--profile", "core", "--write-report"], True),
        ("attack-check", [py, "scripts/replay_attack.py", "--profile", "core"], True),
        ("logs-check", [py, "scripts/validate.py", "--profile", "core", "--logs-only"], True),
        ("render-diagrams", [py, "scripts/render_diagrams.py"], True),
        ("report", [py, "scripts/export_reports.py"], True),
        ("grade", [py, "scripts/grade_submission.py", "--submission", "artifacts/submissions/sample_submission_valid.json"], True),
        ("decks", [py, "scripts/render_decks.py"], True),
        ("student-package", [py, "scripts/package_student.py"], True),
        ("scoreboard", [py, "scripts/scoreboard.py", "start", "--format", "open-hunt"], True),
    ]
    for name, command, required in pipeline:
        steps.append(run_step(name, command, required=required))
    if args.with_screencast and not args.skip_screencast:
        if shutil.which("node"):
            steps.append(run_step("screencast", ["node", "scripts/demo_screencast.mjs", "--url", args.gateway_url], required=False))
        else:
            steps.append({"name": "screencast", "command": "node scripts/demo_screencast.mjs", "returncode": 127, "seconds": 0, "stdout": "", "stderr": "node not found", "required": False})
    summary = load_summary(args.gateway_url, steps)
    gateway_ok = any(check.get("ok") for check in summary["gateway_health"].values())
    summary["gateway_reachable"] = gateway_ok
    write_data(DEMO_DIR / "demo-summary.json", summary)
    write_demo_report(summary)
    write_lesson_site(summary)
    copy_artifact_links()
    if not gateway_ok:
        banner = "=" * 72
        print(banner, file=sys.stderr)
        print(
            f"WARNING: the gateway at {args.gateway_url} is not reachable.\n"
            "The live UI screenshots and screencast will be missing or stale.\n"
            "Run 'make build PROFILE=core' and 'make up PROFILE=core' before 'make demo'\n"
            "to produce a complete live demonstration package.",
            file=sys.stderr,
        )
        print(banner, file=sys.stderr)
    print(f"demo report: {DEMO_DIR / 'demo-report.html'}")
    print(f"web lesson: {SITE_DIR / 'index.html'}")
    if (DEMO_DIR / "screencast.html").exists():
        print(f"screencast: {DEMO_DIR / 'screencast.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
