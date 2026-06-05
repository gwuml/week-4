#!/usr/bin/env python3
"""Replay declared scenarios in one of two honest modes.

Default mode is a telemetry contract check. It does not call the running
services. It confirms that, for every declared scenario step, the expected
victim side telemetry exists in the seeded log stream and belongs to the right
path. This proves the telemetry contract is internally consistent. It is not a
live exploitation proof.

Live mode (--live) drives the intentionally vulnerable services across the
segmented network, pivoting from each hop's reachable source host, and asserts
the real HTTP response. This is the genuine end to end exploitation proof and
requires the stack to be running.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess

from apexlib import ARTIFACT_DIR, GENERATED_DIR, ROOT, load_scenarios, read_jsonl, write_data


# Per step live call map. Each hop is driven from a container that can actually
# reach the target on the segmented network, so the replay respects the same
# segmentation a student must traverse. The expected marker is a real substring
# of the live service response.
LIVE_MAP: dict[str, dict[str, object]] = {
    "pa-1": {"from": "studentbox", "method": "POST", "url": "http://web01:8000/diag",
             "payload": {"cmd": "id", "attack_path_id": "P-A"}, "expect": "uid="},
    "pa-2": {"from": "studentbox", "method": "GET", "url": "http://web01:8000/config",
             "payload": None, "expect": "svc_app"},
    "pa-3": {"from": "web01", "method": "POST", "url": "http://app01:8000/session",
             "payload": {"username": "svc_app", "password": "apex-svc-app-local", "attack_path_id": "P-A"},
             "expect": "svc-app-session-local"},
    "pa-4": {"from": "app01", "method": "POST", "url": "http://sql01:8000/query",
             "payload": {"query": "select backup_target from system_metadata", "db_token": "sql01-metadata-local-token", "attack_path_id": "P-A"},
             "expect": "file01"},
    "pa-5": {"from": "app01", "method": "GET", "url": "http://file01:8000/shares/backup/domain-backup.safe.json?attack_path_id=P-A",
             "payload": None, "expect": "simulated_domain_backup"},
    "pa-6": {"from": "file01", "method": "POST", "url": "http://dc01:8000/proof",
             "payload": {"proof_token": "dc01-simulated-proof-local-token", "attack_path_id": "P-A"},
             "expect": "APEX-SIMULATED-ADMIN-PROOF"},
    "pb-1": {"from": "ci01", "method": "GET",
             "url": "http://gitea:8000/repos/apex/internal-app/contents/.gitea/workflows/deploy.yml",
             "payload": None, "expect": "ci01-trigger-local-token"},
    "pb-2": {"from": "gitea", "method": "POST", "url": "http://ci01:8000/jobs/deploy-internal-app/run",
             "payload": {"trigger_token": "ci01-trigger-local-token"}, "expect": "app01_deploy_token"},
    "pb-3": {"from": "ci01", "method": "POST", "url": "http://app01:8000/internal/deploy",
             "payload": {"deploy_token": "app01-deploy-local-token"}, "expect": "database_connection"},
    "pb-4": {"from": "app01", "method": "POST", "url": "http://sql01:8000/query",
             "payload": {"query": "select backup_target from system_metadata", "db_token": "sql01-metadata-local-token", "attack_path_id": "P-B"},
             "expect": "apex_business"},
    "pc-1": {"from": "app01", "method": "GET", "url": "http://file01:8000/shares/backup",
             "payload": None, "expect": "domain-backup"},
    "pc-2": {"from": "file01", "method": "POST", "url": "http://dc01:8000/proof",
             "payload": {"proof_token": "dc01-simulated-proof-local-token", "attack_path_id": "P-C"},
             "expect": "APEX-SIMULATED-ADMIN-PROOF"},
}


LIVE_SNIPPET = (
    "import json,sys,urllib.request,urllib.error\n"
    "method,url,payload,expect=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4]\n"
    "data=payload.encode() if payload!='null' else None\n"
    "req=urllib.request.Request(url,data=data,headers={'content-type':'application/json'},method=method)\n"
    "try:\n"
    "    body=urllib.request.urlopen(req,timeout=5).read().decode()\n"
    "    code=200\n"
    "except urllib.error.HTTPError as e:\n"
    "    body=e.read().decode(); code=e.code\n"
    "print(json.dumps({'code':code,'contains':expect in body,'body':body,'body_preview':body[:200]}))\n"
)


def telemetry_contract(profile: str) -> dict[str, object]:
    events = read_jsonl(GENERATED_DIR / "logs" / "loghub" / "events.jsonl")
    event_index = {(event.get("attack_path_id"), event.get("action")): event for event in events}
    paths = []
    for scenario in load_scenarios(profile):
        if scenario["profile"] != "core" and profile == "core":
            continue
        replayed_steps = []
        for step in scenario["steps"]:
            telemetry_action = step["expected_telemetry"][0]["action"]
            event = event_index.get((scenario["path_id"], telemetry_action))
            replayed_steps.append(
                {
                    "id": step["id"],
                    "target": step["target"],
                    "action": step["action"],
                    "request": step["replay"]["request"],
                    "expect_substring": step["replay"]["expect_substring"],
                    "telemetry_present": event is not None,
                    "success": event is not None,
                    "evidence_ref": event["evidence_ref"] if event else None,
                }
            )
        paths.append(
            {
                "scenario_id": scenario["id"],
                "path_id": scenario["path_id"],
                "profile": scenario["profile"],
                "entry": scenario["entry"],
                "crown_jewel": scenario["crown_jewel"],
                "success": all(step["success"] for step in replayed_steps),
                "steps": replayed_steps,
            }
        )
    return {
        "ok": all(path["success"] for path in paths),
        "mode": "telemetry-contract",
        "note": "Validates that seeded victim side telemetry exists for every declared step. "
        "This is a telemetry contract check, not live exploitation. Run with --live to drive the services.",
        "paths": paths,
    }


def live_call(source: str, spec: dict[str, object]) -> dict[str, object]:
    payload = json.dumps(spec["payload"]) if spec["payload"] is not None else "null"
    command = [
        "docker", "compose", "-f", "compose.yml", "exec", "-T", source,
        "python3", "-c", LIVE_SNIPPET, str(spec["method"]), str(spec["url"]), payload, str(spec["expect"]),
    ]
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    if result.returncode != 0:
        return {"reachable": False, "error": result.stderr.strip()[-200:] or "exec failed"}
    try:
        parsed = json.loads(result.stdout.strip().splitlines()[-1])
    except (json.JSONDecodeError, IndexError):
        return {"reachable": False, "error": "could not parse live response"}
    parsed["reachable"] = True
    return parsed


def live_replay(profile: str) -> dict[str, object]:
    paths = []
    for scenario in load_scenarios(profile):
        if scenario["profile"] != "core" and profile == "core":
            continue
        steps = []
        for step in scenario["steps"]:
            spec = LIVE_MAP.get(step["id"])
            if not spec:
                steps.append({"id": step["id"], "target": step["target"], "success": False,
                              "note": "no live call mapped"})
                continue
            outcome = live_call(str(spec["from"]), spec)
            success = bool(outcome.get("reachable")) and outcome.get("code") == 200 and bool(outcome.get("contains"))
            steps.append(
                {
                    "id": step["id"],
                    "target": step["target"],
                    "from": spec["from"],
                    "url": spec["url"],
                    "expect": spec["expect"],
                    "http_status": outcome.get("code"),
                    "evidence_contains_expect": outcome.get("contains"),
                    "reachable": outcome.get("reachable"),
                    "success": success,
                    "error": outcome.get("error"),
                }
            )
        paths.append(
            {
                "scenario_id": scenario["id"],
                "path_id": scenario["path_id"],
                "profile": scenario["profile"],
                "entry": scenario["entry"],
                "crown_jewel": scenario["crown_jewel"],
                "success": all(step["success"] for step in steps),
                "steps": steps,
            }
        )
    return {
        "ok": all(path["success"] for path in paths),
        "mode": "live",
        "note": "Drove the running services across the segmented network and asserted real responses.",
        "paths": paths,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", default="core")
    parser.add_argument("--live", action="store_true", help="drive the running services across the network")
    args = parser.parse_args()
    if args.live:
        if not shutil.which("docker"):
            print("live mode requires docker and a running stack")
            return 2
        result = live_replay(args.profile)
    else:
        result = telemetry_contract(args.profile)
    write_data(ARTIFACT_DIR / "attack_paths.json", result)
    print(f"wrote {ARTIFACT_DIR / 'attack_paths.json'} mode={result['mode']} ok={result['ok']}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
