#!/usr/bin/env python3
import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib import error, request


WORKSPACE = Path(os.getenv("APEX_WORKSPACE", "/workspace"))
API_URL = os.getenv("APEX_API_URL", "http://edge-gateway:8088/api").rstrip("/")
TOKEN = os.getenv("APEX_TOKEN", "")


def write_jsonl(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, sort_keys=True) + "\n")


def api_request(method: str, path: str, payload: dict | None = None) -> dict:
    headers = {"content-type": "application/json"}
    if TOKEN:
        headers["authorization"] = f"Bearer {TOKEN}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = request.Request(f"{API_URL}{path}", data=data, headers=headers, method=method)
    try:
        with request.urlopen(req, timeout=10) as response:
            body = response.read().decode("utf-8")
            return json.loads(body) if body else {}
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8")
        raise SystemExit(f"API returned {exc.code}: {body}") from exc
    except error.URLError as exc:
        raise SystemExit(f"API unavailable: {exc.reason}") from exc


def cmd_record_step(args: argparse.Namespace) -> None:
    claim = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "team": args.team,
        "path_id": args.path_id,
        "step_id": args.step_id,
        "target": args.target,
        "action": args.action,
        "evidence_ref": args.evidence_ref,
        "mitre": args.mitre,
        "notes": args.notes,
    }
    write_jsonl(WORKSPACE / "claims" / "steps.jsonl", claim)
    print(json.dumps({"recorded": True, "claim": claim}, indent=2, sort_keys=True))


def cmd_submit(args: argparse.Namespace) -> None:
    steps_path = WORKSPACE / "claims" / "steps.jsonl"
    steps = []
    if steps_path.exists():
        with steps_path.open("r", encoding="utf-8") as handle:
            steps = [json.loads(line) for line in handle if line.strip()]
    payload = {"team": args.team, "submission_type": "attack_path_claim", "steps": steps}
    if args.file:
        with Path(args.file).open("r", encoding="utf-8") as handle:
            payload["document"] = json.load(handle)
    result = api_request("POST", "/submissions", payload)
    print(json.dumps(result, indent=2, sort_keys=True))


def cmd_scoreboard(args: argparse.Namespace) -> None:
    path = "/scoreboard"
    if args.team:
        path = f"{path}?team={args.team}"
    result = api_request("GET", path)
    print(json.dumps(result, indent=2, sort_keys=True))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="apex", description="Manual APEX Range claim helper")
    sub = parser.add_subparsers(dest="command", required=True)

    record = sub.add_parser("record-step", help="Record a student-selected step claim in the workspace")
    record.add_argument("--team", required=True)
    record.add_argument("--path-id", required=True, choices=["P-A", "P-B", "P-C", "P-D", "P-E"])
    record.add_argument("--step-id", required=True)
    record.add_argument("--target", required=True)
    record.add_argument("--action", required=True)
    record.add_argument("--evidence-ref", required=True)
    record.add_argument("--mitre", action="append", default=[])
    record.add_argument("--notes", default="")
    record.set_defaults(func=cmd_record_step)

    submit = sub.add_parser("submit", help="Submit recorded claims to the platform API")
    submit.add_argument("--team", required=True)
    submit.add_argument("--file")
    submit.set_defaults(func=cmd_submit)

    scoreboard = sub.add_parser("scoreboard", help="Read the platform scoreboard")
    scoreboard.add_argument("--team")
    scoreboard.set_defaults(func=cmd_scoreboard)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

