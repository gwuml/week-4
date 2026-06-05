#!/usr/bin/env python3
"""Audit and validate a running APEX Range setup."""

from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from apexlib import ARTIFACT_DIR, ROOT, write_data


BASE_SERVICES = [
    "edge-gateway",
    "apex-ui",
    "apex-api",
    "scenario-engine",
    "graph-engine",
    "report-engine",
    "scoreboard",
    "loghub",
    "postgres",
    "redis",
    "studentbox",
    "web01",
    "app01",
    "sql01",
    "file01",
    "dc01",
    "gitea",
    "ci01",
]

LAB_TARGETS = [
    "studentbox",
    "web01",
    "app01",
    "sql01",
    "file01",
    "dc01",
    "gitea",
    "ci01",
]

PROBE_PORTS = [80, 8000, 8088, 5432, 6379, 3000]

SOCKETS_SNIPPET = r"""
python3 - <<'PY'
def read_tcp(path):
    rows = []
    try:
        lines = open(path, encoding="utf-8").read().splitlines()[1:]
    except OSError:
        return rows
    for line in lines:
        parts = line.split()
        local = parts[1]
        state = parts[3]
        if state != "0A":
            continue
        host_hex, port_hex = local.split(":")
        port = int(port_hex, 16)
        rows.append(f"listen tcp {port}")
    return rows

rows = sorted(set(read_tcp("/proc/net/tcp") + read_tcp("/proc/net/tcp6")))
if rows:
    print("\n".join(rows[:40]))
else:
    print("no listening tcp sockets found")
PY
"""


def compose_files(profile: str) -> list[str]:
    files = ["compose.yml"]
    if profile == "full":
        files.extend(["compose.identity.yml", "compose.telemetry.yml", "compose.cloud.yml", "compose.k8s.yml"])
    return files


def compose_command(profile: str, *args: str) -> list[str]:
    command = ["docker", "compose"]
    for file_name in compose_files(profile):
        command.extend(["-f", file_name])
    command.extend(args)
    return command


def run(command: list[str], *, timeout: int = 120) -> dict[str, Any]:
    started = time.time()
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, timeout=timeout, check=False)
    return {
        "command": command,
        "returncode": result.returncode,
        "ok": result.returncode == 0,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "duration_seconds": round(time.time() - started, 3),
    }


def section(name: str) -> None:
    print(f"\n== {name} ==")


def run_gate(name: str, command: list[str], *, timeout: int = 180) -> dict[str, Any]:
    print(f"[run] {name}: {' '.join(command)}")
    result = run(command, timeout=timeout)
    status = "PASS" if result["ok"] else "FAIL"
    print(f"[{status}] {name} ({result['duration_seconds']}s)")
    if result["stdout"].strip():
        print(result["stdout"].strip())
    if result["stderr"].strip():
        print(result["stderr"].strip(), file=sys.stderr)
    return result


def inspect_container(container_id: str) -> dict[str, Any]:
    result = run(["docker", "inspect", container_id], timeout=20)
    if not result["ok"]:
        return {"ok": False, "error": result["stderr"]}
    raw = json.loads(result["stdout"])[0]
    networks = []
    for name, value in raw.get("NetworkSettings", {}).get("Networks", {}).items():
        networks.append(
            {
                "name": name,
                "ip": value.get("IPAddress"),
                "gateway": value.get("Gateway"),
                "mac": value.get("MacAddress"),
            }
        )
    state = raw.get("State", {})
    return {
        "ok": True,
        "name": raw.get("Name", "").lstrip("/"),
        "image": raw.get("Config", {}).get("Image"),
        "status": state.get("Status"),
        "health": (state.get("Health") or {}).get("Status", "n/a"),
        "pid": state.get("Pid"),
        "command": raw.get("Config", {}).get("Cmd"),
        "ports": raw.get("NetworkSettings", {}).get("Ports"),
        "networks": networks,
        "security_opt": raw.get("HostConfig", {}).get("SecurityOpt"),
        "privileged": raw.get("HostConfig", {}).get("Privileged"),
        "mounts": [
            {
                "source": item.get("Source"),
                "destination": item.get("Destination"),
                "mode": item.get("Mode"),
                "rw": item.get("RW"),
            }
            for item in raw.get("Mounts", [])
        ],
    }


def compose_service_ids(profile: str) -> dict[str, str]:
    ids: dict[str, str] = {}
    for service in BASE_SERVICES:
        result = run(compose_command(profile, "ps", "-q", service), timeout=20)
        container_id = result["stdout"].strip()
        if container_id:
            ids[service] = container_id
    return ids


def exec_service(profile: str, service: str, command: str, *, timeout: int = 30) -> dict[str, Any]:
    return run(compose_command(profile, "exec", "-T", service, "sh", "-lc", command), timeout=timeout)


def probe_gateway(port: int) -> dict[str, Any]:
    url = f"http://127.0.0.1:{port}/health"
    try:
        with urllib.request.urlopen(url, timeout=3) as response:
            body = response.read().decode("utf-8", errors="replace")[:200]
            return {"ok": 200 <= response.status < 300, "url": url, "status": response.status, "body": body}
    except urllib.error.HTTPError as exc:
        return {"ok": False, "url": url, "status": exc.code, "error": exc.reason}
    except Exception as exc:
        return {"ok": False, "url": url, "error": str(exc)}


def container_audit(profile: str) -> dict[str, Any]:
    ids = compose_service_ids(profile)
    services: dict[str, Any] = {}
    for service in BASE_SERVICES:
        container_id = ids.get(service)
        if not container_id:
            services[service] = {"running": False, "error": "container not found"}
            continue
        info = inspect_container(container_id)
        socket_result = exec_service(profile, service, SOCKETS_SNIPPET, timeout=20)
        reachability_command = (
            f"APEX_TARGETS={shlex.quote(json.dumps(LAB_TARGETS))} "
            f"APEX_PORTS={shlex.quote(json.dumps(PROBE_PORTS))} "
            "python3 - <<'PY'\n"
            "import json\n"
            "import os\n"
            "import socket\n"
            "targets = json.loads(os.environ['APEX_TARGETS'])\n"
            "ports = json.loads(os.environ['APEX_PORTS'])\n"
            "rows = []\n"
            "for target in targets:\n"
            "    row = {'target': target, 'dns': False, 'ip': None, 'open_ports': []}\n"
            "    try:\n"
            "        row['ip'] = socket.gethostbyname(target)\n"
            "        row['dns'] = True\n"
            "    except Exception as exc:\n"
            "        row['error'] = f'dns: {exc}'\n"
            "        rows.append(row)\n"
            "        continue\n"
            "    for port in ports:\n"
            "        sock = socket.socket()\n"
            "        sock.settimeout(0.35)\n"
            "        try:\n"
            "            sock.connect((target, int(port)))\n"
            "            row['open_ports'].append(port)\n"
            "        except Exception:\n"
            "            pass\n"
            "        finally:\n"
            "            sock.close()\n"
            "    rows.append(row)\n"
            "print(json.dumps(rows, sort_keys=True))\n"
            "PY"
        )
        reachability_result = exec_service(
            profile,
            service,
            reachability_command,
            timeout=45,
        )
        reachability: list[dict[str, Any]] = []
        if reachability_result["ok"] and reachability_result["stdout"].strip():
            try:
                reachability = json.loads(reachability_result["stdout"].splitlines()[-1])
            except json.JSONDecodeError:
                reachability = [{"error": "could not parse reachability output"}]
        services[service] = {
            "running": bool(container_id),
            "container_id": container_id,
            "inspect": info,
            "listening": socket_result["stdout"].splitlines()[:40],
            "listening_ok": socket_result["ok"],
            "reachability": reachability,
            "reachability_ok": reachability_result["ok"],
            "reachability_error": reachability_result["stderr"].strip(),
        }
    return {
        "services": services,
        "all_required_running": all(services.get(service, {}).get("running") for service in BASE_SERVICES),
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# APEX Range Setup Check",
        "",
        f"- profile: `{report['profile']}`",
        f"- verdict: `{report['verdict']}`",
        f"- generated: `{report['generated_at']}`",
        "",
        "## Gates",
        "",
        "| Gate | Result | Duration |",
        "|---|---:|---:|",
    ]
    for name, gate in report["gates"].items():
        lines.append(f"| {name} | {'PASS' if gate['ok'] else 'FAIL'} | {gate['duration_seconds']}s |")
    lines.extend(["", "## Gateway", ""])
    gateway = report["gateway"]
    lines.append(f"- `{gateway['url']}`: {'PASS' if gateway['ok'] else 'FAIL'}")
    if gateway.get("status"):
        lines.append(f"- status: `{gateway['status']}`")
    if gateway.get("error"):
        lines.append(f"- error: `{gateway['error']}`")
    lines.extend(["", "## Services", ""])
    lines.append("| Service | Status | Health | Networks | Listening |")
    lines.append("|---|---|---|---|---|")
    for service, item in report["containers"]["services"].items():
        inspect = item.get("inspect", {})
        networks = ", ".join(f"{net['name']} {net['ip']}" for net in inspect.get("networks", []))
        listening = "<br>".join(line.replace("|", "\\|") for line in item.get("listening", [])[:8])
        lines.append(
            f"| {service} | {inspect.get('status', 'missing')} | {inspect.get('health', 'n/a')} | "
            f"{networks or '-'} | {listening or '-'} |"
        )
    lines.extend(["", "## Reachability", ""])
    for service, item in report["containers"]["services"].items():
        lines.append(f"### {service}")
        for row in item.get("reachability", []):
            ports = ",".join(str(port) for port in row.get("open_ports", [])) or "-"
            lines.append(f"- {row.get('target')}: ip `{row.get('ip')}` open ports `{ports}`")
        lines.append("")
    if report["failures"]:
        lines.extend(["## Failures", ""])
        lines.extend(f"- {failure}" for failure in report["failures"])
    if report["next_actions"]:
        lines.extend(["", "## Next Actions", ""])
        lines.extend(f"- {action}" for action in report["next_actions"])
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit and validate APEX Range setup")
    parser.add_argument("--profile", default="core")
    parser.add_argument("--skip-ui", action="store_true")
    parser.add_argument("--skip-live", action="store_true")
    args = parser.parse_args()

    gates: dict[str, Any] = {}
    section("Static checks")
    gates["doctor"] = run_gate("doctor", [sys.executable, "scripts/doctor.py"])
    gates["validate"] = run_gate(
        "validate",
        [sys.executable, "scripts/validate.py", "--profile", args.profile, "--write-report"],
    )
    gates["logs-check"] = run_gate(
        "logs-check",
        [sys.executable, "scripts/validate.py", "--profile", args.profile, "--logs-only"],
    )

    section("Docker range audit")
    containers = container_audit(args.profile)
    for service, item in containers["services"].items():
        inspect = item.get("inspect", {})
        networks = ", ".join(f"{net['name']}={net['ip']}" for net in inspect.get("networks", [])) or "-"
        print(f"[container] {service}: {inspect.get('status', 'missing')} health={inspect.get('health', 'n/a')} networks={networks}")

    section("Gateway")
    gateway = probe_gateway(8088)
    print(f"[{'PASS' if gateway['ok'] else 'FAIL'}] {gateway['url']}")

    if args.skip_live:
        gates["attack-check-live"] = {"ok": True, "skipped": True, "duration_seconds": 0, "stdout": "", "stderr": ""}
    else:
        section("Live path validation")
        gates["attack-check-live"] = run_gate(
            "attack-check-live",
            [sys.executable, "scripts/replay_attack.py", "--profile", args.profile, "--live"],
            timeout=240,
        )

    if args.skip_ui:
        gates["ui-check"] = {"ok": True, "skipped": True, "duration_seconds": 0, "stdout": "", "stderr": ""}
    else:
        section("Browser validation")
        gates["ui-check"] = run_gate("ui-check", ["npm", "run", "test:ui"], timeout=300)

    failures: list[str] = []
    for name, gate in gates.items():
        if not gate.get("ok"):
            failures.append(f"{name} failed")
    if not containers["all_required_running"]:
        failures.append("one or more required containers are not running")
    for service, item in containers["services"].items():
        inspect = item.get("inspect", {})
        if item.get("running") and inspect.get("status") != "running":
            failures.append(f"{service} status is {inspect.get('status')}")
        health = inspect.get("health")
        if health not in {"healthy", "n/a"}:
            failures.append(f"{service} health is {health}")
        if item.get("running") and not item.get("reachability_ok"):
            failures.append(f"{service} reachability probe failed")
    if not gateway["ok"]:
        failures.append("gateway health is not reachable on http://127.0.0.1:8088/health")

    next_actions = []
    if not containers["all_required_running"]:
        next_actions.append("Run `make build PROFILE=core` and `make up PROFILE=core`, then rerun `make check-setup`.")
    if not gateway["ok"]:
        next_actions.append("Check `docker compose -f compose.yml ps` and `docker compose -f compose.yml logs edge-gateway`.")
    if gates.get("attack-check-live", {}).get("ok") is False:
        next_actions.append("Use `make attack-check-live PROFILE=core` for focused live path replay diagnostics.")
    if gates.get("ui-check", {}).get("ok") is False:
        next_actions.append("Use `make ui-check` for focused Playwright output.")

    report = {
        "profile": args.profile,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "verdict": "GO" if not failures else "NO_GO",
        "gates": gates,
        "containers": containers,
        "gateway": gateway,
        "failures": failures,
        "next_actions": next_actions,
    }

    out_dir = ARTIFACT_DIR / "reports"
    write_data(out_dir / "check-setup.json", report)
    (out_dir / "check-setup.md").write_text(render_markdown(report), encoding="utf-8")

    section("Verdict")
    print(f"{report['verdict']} - reports written to {out_dir / 'check-setup.json'} and {out_dir / 'check-setup.md'}")
    for failure in failures:
        print(f"ERROR {failure}", file=sys.stderr)
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
