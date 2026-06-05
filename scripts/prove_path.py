#!/usr/bin/env python3
"""Run and explain a live attack path proof inside the local APEX Range."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from typing import Any

from apexlib import ARTIFACT_DIR, ROOT, load_scenarios, write_data
from replay_attack import LIVE_MAP, LIVE_SNIPPET


STEP_MEANINGS = {
    "pa-1": "web01 is vulnerable because a public diagnostics endpoint accepts a controlled command and returns execution output.",
    "pa-2": "The response exposes svc_app credentials and an app01 backend URL, creating the next identity edge.",
    "pa-3": "The reused svc_app credential authenticates to app01, proving a trust-boundary pivot.",
    "pa-4": "app01 can use database metadata access to discover that backups are stored on file01.",
    "pa-5": "file01 exposes a readable simulated domain backup artifact through an overbroad backup share.",
    "pa-6": "The backup artifact contains a safe proof token accepted by dc01, proving crown-jewel reachability without real dumping.",
    "pb-1": "Source control exposes a CI trigger token in a workflow file.",
    "pb-2": "The trigger token starts a CI job that reveals an app01 deploy token.",
    "pb-3": "ci01 can use the deploy token to reach app01 deployment metadata.",
    "pb-4": "The deployment path inherits database trust and reaches business data metadata.",
    "pc-1": "The backup share is browsable and reveals the simulated domain backup artifact.",
    "pc-2": "The backup artifact proves identity impact through a safe dc01 proof endpoint.",
}


def run_live_call(source: str, spec: dict[str, object]) -> dict[str, object]:
    payload = json.dumps(spec["payload"]) if spec["payload"] is not None else "null"
    command = [
        "docker",
        "compose",
        "-f",
        "compose.yml",
        "exec",
        "-T",
        source,
        "python3",
        "-c",
        LIVE_SNIPPET,
        str(spec["method"]),
        str(spec["url"]),
        payload,
        str(spec["expect"]),
    ]
    started = time.time()
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, check=False)
    duration = round(time.time() - started, 3)
    if result.returncode != 0:
        return {
            "ok": False,
            "duration_seconds": duration,
            "command": command,
            "error": result.stderr.strip()[-500:] or result.stdout.strip()[-500:] or "exec failed",
        }
    try:
        parsed = json.loads(result.stdout.strip().splitlines()[-1])
    except (json.JSONDecodeError, IndexError):
        return {
            "ok": False,
            "duration_seconds": duration,
            "command": command,
            "error": "could not parse live response",
            "stdout": result.stdout[-500:],
        }
    return {
        "ok": parsed.get("code") == 200 and bool(parsed.get("contains")),
        "duration_seconds": duration,
        "command": command,
        "http_status": parsed.get("code"),
        "contains_expected": parsed.get("contains"),
        "body": parsed.get("body"),
        "pretty_body": pretty_json(parsed.get("body")),
    }


def find_scenario(path_id: str) -> dict[str, Any]:
    for scenario in load_scenarios("core"):
        if scenario["path_id"] == path_id:
            return scenario
    raise SystemExit(f"unknown path id: {path_id}")


def evidence_file(step: dict[str, Any]) -> str:
    telemetry = step.get("expected_telemetry", [])
    if not telemetry:
        return "-"
    return str(telemetry[0].get("file", "-"))


def pretty_json(value: object) -> str:
    if not isinstance(value, str):
        return ""
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        return value
    return json.dumps(parsed, indent=2, sort_keys=True)


def response_summary(step_id: str, pretty_body: str) -> list[str]:
    if not pretty_body:
        return []
    try:
        body = json.loads(pretty_body)
    except json.JSONDecodeError:
        return [pretty_body[:500]]
    if step_id == "pa-1":
        return [f"command output: {body.get('output')}"]
    if step_id == "pa-2":
        account = body.get("config", {}).get("service_account", {})
        return [
            f"backend: {body.get('config', {}).get('backend')}",
            f"username: {account.get('username')}",
            f"password: {account.get('password')}",
        ]
    if step_id == "pa-3":
        return [f"app01 session token: {body.get('token')}"]
    if step_id == "pa-4":
        rows = body.get("rows", [])
        row = rows[0] if rows else {}
        return [
            f"backup target: {row.get('backup_target')}",
            f"backup artifact: {row.get('artifact')}",
        ]
    if step_id == "pa-5":
        artifact = body.get("artifact", {})
        return [
            f"artifact type: {artifact.get('artifact_type')}",
            f"proof token: {artifact.get('simulated_admin_proof_token')}",
            f"contains real credentials: {artifact.get('contains_real_credentials')}",
        ]
    if step_id == "pa-6":
        return [
            f"proof: {body.get('proof')}",
            f"real dump performed: {body.get('real_dump_performed')}",
        ]
    return []


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        f"# Live Proof {report['path_id']}",
        "",
        f"- verdict: `{report['verdict']}`",
        f"- scenario: `{report['scenario']}`",
        f"- entry: `{report['entry']}`",
        f"- crown jewel: `{report['crown_jewel']}`",
        "",
        "## Steps",
        "",
        "| Step | From | Target | Action | Root cause | Evidence | Result |",
        "|---|---|---|---|---|---|---|",
    ]
    for step in report["steps"]:
        lines.append(
            f"| {step['id']} | {step['from']} | {step['target']} | {step['action']} | "
            f"{step['root_cause']} | {step['telemetry_file']} | {step['result']} |"
        )
        lines.append("")
        lines.append(f"Meaning: {step['meaning']}")
        for item in step.get("summary", []):
            lines.append(f"- {item}")
    lines.extend(["", "## Teaching Point", ""])
    lines.append(
        "The Environment Map proves network placement and reachability. "
        "The Attack Graph and Telemetry Explorer prove exploitable conditions, root cause, and evidence. "
        "Same-subnet reachability is only the starting point."
    )
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", default="P-A")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    scenario = find_scenario(args.path)
    print(f"Live proof for {scenario['path_id']}: {scenario['name']}")
    print(f"Entry: {scenario['entry']}  Crown jewel: {scenario['crown_jewel']}")
    print()

    steps = []
    for index, step in enumerate(scenario["steps"], start=1):
        spec = LIVE_MAP.get(step["id"])
        if not spec:
            outcome = {"ok": False, "error": "no live call mapped"}
            source = "-"
            url = "-"
            expected = "-"
        else:
            source = str(spec["from"])
            url = str(spec["url"])
            expected = str(spec["expect"])
            outcome = {"ok": True, "dry_run": True} if args.dry_run else run_live_call(source, spec)
        result = "PASS" if outcome.get("ok") else "FAIL"
        print(f"{index}. {step['id']} {source} -> {step['target']}")
        print(f"   action: {step['action']}")
        print(f"   why: {step['root_cause']}")
        print(f"   call: {url}")
        print(f"   expect: {expected}")
        print(f"   evidence: {evidence_file(step)}")
        print(f"   result: {result}")
        meaning = STEP_MEANINGS.get(step["id"], step["root_cause"])
        summary = response_summary(step["id"], str(outcome.get("pretty_body", "")))
        print(f"   what this proves: {meaning}")
        for item in summary:
            print(f"   key output: {item}")
        if outcome.get("pretty_body"):
            print("   readable response:")
            for line in str(outcome["pretty_body"]).splitlines():
                print(f"     {line}")
        if outcome.get("error"):
            print(f"   error: {outcome['error']}")
        print()
        steps.append(
            {
                "id": step["id"],
                "from": source,
                "target": step["target"],
                "action": step["action"],
                "root_cause": step["root_cause"],
                "url": url,
                "expected": expected,
                "telemetry_file": evidence_file(step),
                "result": result,
                "meaning": meaning,
                "summary": summary,
                "outcome": outcome,
            }
        )

    ok = all(step["result"] == "PASS" for step in steps)
    report = {
        "path_id": scenario["path_id"],
        "scenario": scenario["name"],
        "entry": scenario["entry"],
        "crown_jewel": scenario["crown_jewel"],
        "verdict": "PASS" if ok else "FAIL",
        "steps": steps,
    }
    stem = scenario["path_id"].lower().replace("-", "-")
    out_dir = ARTIFACT_DIR / "reports"
    write_data(out_dir / f"{stem}-live-proof.json", report)
    (out_dir / f"{stem}-live-proof.md").write_text(render_markdown(report), encoding="utf-8")
    print(f"Report: {out_dir / f'{stem}-live-proof.md'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
