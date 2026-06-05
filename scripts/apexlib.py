#!/usr/bin/env python3
"""Shared deterministic helpers for Worker 5 scripts."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import time
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[1]
SCENARIO_DIR = ROOT / "scenarios"
SEED_DIR = ROOT / "seeds"
GENERATED_DIR = ROOT / "generated"
ARTIFACT_DIR = ROOT / "artifacts"
INSTRUCTOR_DIR = ROOT / "instructor"

TELEMETRY_FIELDS = [
    "event_id",
    "timestamp",
    "run_id",
    "variant",
    "host",
    "service",
    "event_type",
    "actor",
    "source",
    "target",
    "action",
    "result",
    "attack_path_id",
    "mitre",
    "message",
    "evidence_ref",
]

NETWORKS = [
    {"name": "edge_net", "cidr": "10.10.0.0/24", "internal": False},
    {"name": "dmz", "cidr": "10.10.10.0/24", "internal": True},
    {"name": "appnet", "cidr": "10.10.20.0/24", "internal": True},
    {"name": "datanet", "cidr": "10.10.30.0/24", "internal": True},
    {"name": "identity", "cidr": "10.10.40.0/24", "internal": True},
    {"name": "devnet", "cidr": "10.10.50.0/24", "internal": True},
    {"name": "mgmt", "cidr": "10.10.60.0/24", "internal": True},
    {"name": "cloudsim", "cidr": "10.10.70.0/24", "internal": True},
    {"name": "k8snet", "cidr": "10.10.80.0/24", "internal": True},
]

HOSTS = [
    {"id": "studentbox", "type": "host", "networks": ["dmz"], "role": "attacker_workstation"},
    {"id": "web01", "type": "host", "networks": ["dmz", "appnet"], "role": "public_web"},
    {"id": "app01", "type": "host", "networks": ["appnet", "datanet"], "role": "business_app"},
    {"id": "sql01", "type": "host", "networks": ["datanet"], "role": "database"},
    {"id": "file01", "type": "host", "networks": ["datanet", "identity"], "role": "file_backup"},
    {"id": "dc01", "type": "host", "networks": ["identity"], "role": "simulated_domain_controller"},
    {"id": "gitea", "type": "host", "networks": ["devnet", "appnet"], "role": "source_control"},
    {"id": "ci01", "type": "host", "networks": ["devnet", "appnet", "datanet"], "role": "ci_bridge"},
]


class ValidationError(Exception):
    pass


def canonical_dumps(data: Any) -> str:
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=True) + "\n"


def canonical_line(data: Any) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def load_data(path: Path) -> Any:
    text = path.read_text(encoding="utf-8")
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValidationError(f"{path}: expected JSON-compatible YAML: {exc}") from exc


def write_data(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(canonical_dumps(data), encoding="utf-8")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, events: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(canonical_line(event) for event in events) + "\n", encoding="utf-8")


def scenario_files(profile: str | None = None) -> list[Path]:
    files = sorted(SCENARIO_DIR.glob("*.yaml"))
    if profile is None or profile == "all":
        return files
    selected = []
    for path in files:
        data = load_data(path)
        if data["profile"] == profile:
            selected.append(path)
    return selected


def load_scenarios(profile: str | None = None) -> list[dict[str, Any]]:
    return [load_data(path) for path in scenario_files(profile)]


def stable_digest(seed: str, variant: str, label: str, length: int = 32) -> str:
    raw = f"apex:{seed}:{variant}:{label}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:length]


def stable_int(seed: str, variant: str, label: str, modulo: int) -> int:
    return int(stable_digest(seed, variant, label, 12), 16) % modulo


def stable_event_id(run_id: str, path_id: str | None, action: str, index: int) -> str:
    raw = f"{run_id}:{path_id}:{action}:{index}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:24]


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_hash(path: Path, patterns: tuple[str, ...] = ("*",)) -> str:
    h = hashlib.sha256()
    files: list[Path] = []
    for pattern in patterns:
        files.extend(path.glob(pattern))
    for item in sorted(set(files)):
        if item.is_file():
            h.update(str(item.relative_to(ROOT)).encode("utf-8"))
            h.update(b"\0")
            h.update(item.read_bytes())
            h.update(b"\0")
    return h.hexdigest()


def validate_schema(data: Any, schema: dict[str, Any], path: str = "$") -> list[str]:
    errors: list[str] = []
    if "anyOf" in schema:
        option_errors = [validate_schema(data, option, path) for option in schema["anyOf"]]
        if not any(not item for item in option_errors):
            errors.append(f"{path}: does not match any allowed schema")
        return errors
    schema_type = schema.get("type")
    if schema_type:
        type_ok = {
            "object": isinstance(data, dict),
            "array": isinstance(data, list),
            "string": isinstance(data, str),
            "integer": isinstance(data, int) and not isinstance(data, bool),
            "number": isinstance(data, (int, float)) and not isinstance(data, bool),
            "null": data is None,
            "boolean": isinstance(data, bool),
        }[schema_type]
        if not type_ok:
            errors.append(f"{path}: expected {schema_type}")
            return errors
    if "enum" in schema and data not in schema["enum"]:
        errors.append(f"{path}: expected one of {schema['enum']}")
    if isinstance(data, str):
        if "minLength" in schema and len(data) < schema["minLength"]:
            errors.append(f"{path}: string too short")
        if "pattern" in schema and not re.search(schema["pattern"], data):
            errors.append(f"{path}: does not match {schema['pattern']}")
    if isinstance(data, int):
        if "minimum" in schema and data < schema["minimum"]:
            errors.append(f"{path}: below minimum {schema['minimum']}")
        if "maximum" in schema and data > schema["maximum"]:
            errors.append(f"{path}: above maximum {schema['maximum']}")
    if isinstance(data, list):
        if "minItems" in schema and len(data) < schema["minItems"]:
            errors.append(f"{path}: too few items")
        item_schema = schema.get("items")
        if item_schema:
            for index, item in enumerate(data):
                errors.extend(validate_schema(item, item_schema, f"{path}[{index}]"))
    if isinstance(data, dict):
        required = schema.get("required", [])
        for key in required:
            if key not in data:
                errors.append(f"{path}.{key}: required")
        if schema.get("additionalProperties") is False:
            allowed = set(schema.get("properties", {}))
            for key in data:
                if key not in allowed:
                    errors.append(f"{path}.{key}: unexpected property")
        for key, child_schema in schema.get("properties", {}).items():
            if key in data:
                errors.extend(validate_schema(data[key], child_schema, f"{path}.{key}"))
    return errors


def validate_telemetry_event(event: dict[str, Any]) -> list[str]:
    errors = []
    for field in TELEMETRY_FIELDS:
        if field not in event:
            errors.append(f"missing telemetry field {field}")
    if errors:
        return errors
    if not isinstance(event["mitre"], list):
        errors.append("mitre must be a list")
    if event["result"] not in {"success", "failure", "noise"}:
        errors.append("result must be success, failure, or noise")
    try:
        datetime.fromisoformat(event["timestamp"].replace("Z", "+00:00"))
    except ValueError:
        errors.append("timestamp must be ISO 8601")
    return errors


def build_edge_id(step_id: str, source: str, target: str) -> str:
    return f"{step_id}:{source}->{target}"


def scenario_edges(scenarios: list[dict[str, Any]]) -> list[dict[str, Any]]:
    edges: list[dict[str, Any]] = []
    for scenario in sorted(scenarios, key=lambda item: item["id"]):
        for step in scenario["steps"]:
            graph_edge = step["expected_graph_edges"][0]
            likelihood = 2 + scenario["difficulty"] // 2
            impact = scenario["crown_jewel_value"]
            exposure = round(0.45 + (scenario["difficulty"] * 0.08), 2)
            detectability = round(0.85 - (len(step["mitre"]) * 0.05), 2)
            edges.append(
                {
                    "id": build_edge_id(step["id"], graph_edge["from"], graph_edge["to"]),
                    "from": graph_edge["from"],
                    "to": graph_edge["to"],
                    "type": graph_edge["type"],
                    "path_id": scenario["path_id"],
                    "step_id": step["id"],
                    "likelihood": likelihood,
                    "impact": impact,
                    "exposure_factor": exposure,
                    "detectability_modifier": detectability,
                    "risk_score": round(likelihood * impact * exposure * detectability, 4),
                }
            )
    return sorted(edges, key=lambda item: item["id"])


def graph_from_edges(edges: list[dict[str, Any]]) -> dict[str, Any]:
    node_ids = {item["from"] for item in edges} | {item["to"] for item in edges}
    for host in HOSTS:
        node_ids.add(host["id"])
    nodes = []
    for node_id in sorted(node_ids):
        host = next((item for item in HOSTS if item["id"] == node_id), None)
        nodes.append({"id": node_id, "type": host["type"] if host else infer_node_type(node_id)})
    return {"nodes": nodes, "edges": sorted(edges, key=lambda item: item["id"])}


def infer_node_type(node_id: str) -> str:
    if node_id.startswith("svc_"):
        return "service_account"
    if node_id.endswith("_token"):
        return "token"
    if node_id.endswith("_artifact"):
        return "credential"
    if node_id in {"payroll_records", "customer_orders", "identity_admin_proof"}:
        return "crown_jewel"
    return "service"


def make_event(
    *,
    run_id: str,
    variant: str,
    scenario: dict[str, Any] | None,
    step: dict[str, Any] | None,
    telemetry: dict[str, Any],
    timestamp: datetime,
    index: int,
    actor: str,
    source: str,
    result: str,
    event_class: str,
) -> dict[str, Any]:
    path_id = scenario["path_id"] if scenario else None
    action = telemetry["action"]
    target = step["target"] if step else telemetry.get("target", "platform")
    host = telemetry["file"].split("/", 1)[0]
    event = {
        "action": action,
        "actor": actor,
        "attack_path_id": path_id,
        "event_id": stable_event_id(run_id, path_id, action, index),
        "event_type": telemetry["event_type"],
        "evidence_ref": f"{telemetry['file']}#{index:04d}",
        "host": host,
        "message": telemetry.get("message") or f"{action} observed on {host}",
        "mitre": step["mitre"] if step else [],
        "result": result,
        "run_id": run_id,
        "service": host,
        "source": source,
        "target": target,
        "timestamp": timestamp.isoformat().replace("+00:00", "Z"),
        "variant": variant,
        "event_class": event_class,
    }
    return event


def telemetry_for_scenarios(seed: str, variant: str, scenarios: list[dict[str, Any]]) -> list[dict[str, Any]]:
    run_id = stable_digest(seed, variant, "run", 16)
    start = datetime(2026, 1, 17, 14, 0, tzinfo=timezone.utc)
    events: list[dict[str, Any]] = []
    noise_actions = [
        ("web01/access.jsonl", "http_request", "health_check", "edge-gateway", "web01"),
        ("app01/auth.jsonl", "authentication", "routine_service_refresh", "svc_app", "app01"),
        ("sql01/query.jsonl", "database_query", "inventory_lookup", "app01", "sql01"),
        ("file01/share.jsonl", "share_access", "backup_rotation_check", "backup_agent", "file01"),
        ("gitea/audit.jsonl", "repository_access", "developer_clone", "developer01", "gitea"),
        ("ci01/build.jsonl", "ci_build", "scheduled_build", "ci_scheduler", "ci01"),
    ]
    index = 1
    for offset, item in enumerate(noise_actions):
        file_name, event_type, action, source, target = item
        events.append(
            make_event(
                run_id=run_id,
                variant=variant,
                scenario=None,
                step=None,
                telemetry={
                    "file": file_name,
                    "event_type": event_type,
                    "action": action,
                    "target": target,
                    "message": f"benign {action} background event",
                },
                timestamp=start + timedelta(seconds=offset * 37 + stable_int(seed, variant, action, 9)),
                index=index,
                actor=source,
                source=source,
                result="noise",
                event_class="noise",
            )
        )
        index += 1
    core_scenarios = [item for item in scenarios if item["profile"] == "core"]
    for scenario in sorted(core_scenarios, key=lambda item: item["path_id"]):
        source = scenario["entry"]
        for step_index, step in enumerate(scenario["steps"], start=1):
            telemetry = step["expected_telemetry"][0]
            events.append(
                make_event(
                    run_id=run_id,
                    variant=variant,
                    scenario=scenario,
                    step=step,
                    telemetry=telemetry,
                    timestamp=start + timedelta(minutes=4 + index, seconds=step_index * 11),
                    index=index,
                    actor=scenario["persona"],
                    source=source,
                    result="success",
                    event_class="attack",
                )
            )
            source = step["target"]
            index += 1
        for decoy in scenario["decoys"]:
            events.append(
                make_event(
                    run_id=run_id,
                    variant=variant,
                    scenario=scenario,
                    step={"target": decoy["target"], "mitre": []},
                    telemetry={
                        "file": f"{decoy['target']}/access.jsonl" if decoy["target"] == "web01" else "loghub/events.jsonl",
                        "event_type": "decoy",
                        "action": "decoy_observed",
                        "message": f"{decoy['id']} marked as {decoy['reality']}",
                    },
                    timestamp=start + timedelta(minutes=20 + index),
                    index=index,
                    actor="grading_seed",
                    source=scenario["entry"],
                    result="failure",
                    event_class="decoy",
                )
            )
            index += 1
    return sorted(events, key=lambda item: (item["timestamp"], item["event_id"]))


def write_telemetry(events: list[dict[str, Any]]) -> None:
    log_root = GENERATED_DIR / "logs"
    if log_root.exists():
        shutil.rmtree(log_root)
    per_file: dict[str, list[dict[str, Any]]] = {}
    aggregate = "loghub/events.jsonl"
    for event in events:
        evidence_file = event["evidence_ref"].split("#", 1)[0]
        per_file.setdefault(evidence_file, []).append(event)
        # The aggregate loghub stream holds every event exactly once. Events that
        # already reference the aggregate file must not be appended a second time.
        if evidence_file != aggregate:
            per_file.setdefault(aggregate, []).append(event)
    for relative, file_events in sorted(per_file.items()):
        write_jsonl(log_root / relative, file_events)


def ensure_artifact_dirs() -> None:
    for path in [
        GENERATED_DIR,
        ROOT / "workspace",
        ARTIFACT_DIR / "junit",
        ARTIFACT_DIR / "coverage",
        ARTIFACT_DIR / "screenshots",
        ARTIFACT_DIR / "submissions",
        ARTIFACT_DIR / "reports",
        ARTIFACT_DIR / "decks",
        ARTIFACT_DIR / "diagrams",
    ]:
        path.mkdir(parents=True, exist_ok=True)
        keep = path / ".gitkeep"
        if not keep.exists():
            keep.write_text("", encoding="utf-8")


def copy_tree_filtered(source: Path, target: Path, excludes: set[str]) -> None:
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    for item in sorted(ROOT.rglob("*")):
        if ".git" in item.parts:
            continue
        rel = item.relative_to(ROOT)
        if any(part in excludes for part in rel.parts):
            continue
        if item.is_dir():
            (target / rel).mkdir(parents=True, exist_ok=True)
        elif item.is_file():
            (target / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target / rel)


def write_zip_from_dir(source: Path, zip_path: Path) -> None:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    fixed_time = (2026, 1, 1, 0, 0, 0)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for item in sorted(source.rglob("*")):
            if item.is_file():
                rel = item.relative_to(source).as_posix()
                info = zipfile.ZipInfo(rel, fixed_time)
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, item.read_bytes())


def parse_profile_arg() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", default=os.environ.get("PROFILE", "core"))
    return parser
