#!/usr/bin/env python3
"""Host and contract readiness checks for APEX Range."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from apexlib import ROOT, ValidationError, load_data


REQUIRED_DIRS = [
    "services",
    "scripts",
    "seeds",
    "scenarios",
    "docs",
    "decks",
    "competition",
    "generated",
    "workspace",
    "artifacts",
]

CORE_ATTACHMENTS = {
    "studentbox": {"dmz"},
    "web01": {"dmz", "appnet"},
    "app01": {"appnet", "datanet"},
    "sql01": {"datanet"},
    "file01": {"datanet", "identity"},
    "dc01": {"identity"},
    "gitea": {"devnet", "appnet"},
    "ci01": {"devnet", "appnet", "datanet"},
    "edge-gateway": {"edge_net", "mgmt"},
    "apex-ui": {"mgmt"},
    "apex-api": {"mgmt"},
    "scenario-engine": {"mgmt"},
    "graph-engine": {"mgmt"},
    "report-engine": {"mgmt"},
    "scoreboard": {"mgmt"},
    "loghub": {"mgmt"},
    "postgres": {"mgmt"},
    "redis": {"mgmt"},
}

NETWORK_CIDRS = {
    "edge_net": "10.10.0.0/24",
    "dmz": "10.10.10.0/24",
    "appnet": "10.10.20.0/24",
    "datanet": "10.10.30.0/24",
    "identity": "10.10.40.0/24",
    "devnet": "10.10.50.0/24",
    "mgmt": "10.10.60.0/24",
}


def require_tools() -> list[str]:
    errors = []
    for tool in ["python3", "docker", "npm"]:
        if not shutil.which(tool):
            errors.append(f"missing required tool: {tool}")
    return errors


def compose_config() -> dict[str, Any]:
    if shutil.which("docker"):
        result = subprocess.run(
            ["docker", "compose", "-f", "compose.yml", "config", "--format", "json"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        if result.returncode == 0:
            import json

            return json.loads(result.stdout)
    return load_data(ROOT / "compose.yml")


def check_compose() -> list[str]:
    errors: list[str] = []
    try:
        config = compose_config()
    except Exception as exc:
        return [f"compose config failed: {exc}"]
    services = config.get("services", {})
    networks = config.get("networks", {})
    for service, expected in CORE_ATTACHMENTS.items():
        actual_networks = services.get(service, {}).get("networks", {})
        actual = set(actual_networks.keys() if isinstance(actual_networks, dict) else actual_networks)
        if actual != expected:
            errors.append(f"{service} networks expected {sorted(expected)} got {sorted(actual)}")
    published = {
        name: services.get(name, {}).get("ports")
        for name in sorted(services)
        if services.get(name, {}).get("ports")
    }
    if set(published) != {"edge-gateway"}:
        errors.append(f"only edge-gateway may publish ports, got {sorted(published)}")
    edge_ports = published.get("edge-gateway", [])
    if not any("8088" in str(port) for port in edge_ports):
        errors.append("edge-gateway must publish 8088")
    student = services.get("studentbox", {})
    if student.get("privileged"):
        errors.append("studentbox must not be privileged")
    mounts = str(student.get("volumes", ""))
    if "docker.sock" in mounts:
        errors.append("studentbox must not mount the Docker socket")
    if "workspace" not in mounts:
        errors.append("studentbox must mount only the workspace")
    for network, cidr in NETWORK_CIDRS.items():
        actual = networks.get(network, {})
        ipam = actual.get("ipam", {}).get("config", [])
        seen = ipam[0].get("subnet") if ipam else None
        if seen != cidr:
            errors.append(f"{network} CIDR expected {cidr} got {seen}")
        if network != "edge_net" and actual.get("internal") is not True:
            errors.append(f"{network} must be internal")
    return errors


def check_dirs() -> list[str]:
    return [f"missing directory: {item}" for item in REQUIRED_DIRS if not (ROOT / item).exists()]


def check_prose() -> list[str]:
    errors = []
    excluded = {"node_modules", ".pytest_cache", ".git", ".venv", "dist"}
    for path in ROOT.rglob("*"):
        if not path.is_file() or any(part in excluded for part in path.parts):
            continue
        if path.suffix.lower() not in {".md", ".yml", ".yaml", ".json", ".py", ".ts", ".tsx", ".css", ".html", ".mmd", ".txt"}:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if "\u2014" in text:
            errors.append(f"em dash found in {path.relative_to(ROOT)}")
    return errors


def main() -> int:
    errors = []
    errors.extend(require_tools())
    errors.extend(check_dirs())
    errors.extend(check_compose())
    errors.extend(check_prose())
    if errors:
        for error in errors:
            print(f"ERROR {error}", file=sys.stderr)
        return 1
    print("doctor ok")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ValidationError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        raise SystemExit(1)
