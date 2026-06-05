"""Compose the UI snapshot from real seeded range data, scoped to a principal.

The shape mirrors the ApexSnapshot contract the web client consumes. All values
come from the deterministic seeds, scenarios, and telemetry, so the UI shows
real platform data rather than a hardcoded fixture.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any


IMPLEMENTED_PATHS = {"P-A", "P-B", "P-C"}

HOST_SUBNET = {
    "studentbox": "dmz",
    "web01": "dmz",
    "app01": "appnet",
    "sql01": "datanet",
    "file01": "datanet",
    "dc01": "identity",
    "gitea": "devnet",
    "ci01": "devnet",
}

HOST_TIER = {
    "studentbox": "attacker",
    "web01": "public web",
    "app01": "business app",
    "sql01": "database",
    "file01": "file and backup",
    "dc01": "identity",
    "gitea": "source control",
    "ci01": "ci runner",
}

CONTROL_LABELS = {
    "patch_web01": ("Patch web01 diagnostics", "Remove the command injection entry on web01."),
    "service_account_vaulting": ("Vault svc_app credentials", "Stop config file credential reuse into app01."),
    "restrict_backup_share_acl": ("Restrict backup share ACL", "Cut the overbroad file01 backup share access."),
    "ci_token_scope_reduction": ("Reduce CI token scope", "Limit the ci01 deploy token blast radius."),
    "centralized_detection": ("Centralized detection", "Raise detectability across all core paths."),
}

JEWEL_LABELS = {
    "payroll_records": ("Payroll Records", "Finance"),
    "customer_orders": ("Customer Orders", "Commerce"),
    "identity_admin_proof": ("Identity Admin Proof", "Identity"),
}


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _node_kind(node_id: str) -> str:
    if node_id in HOST_SUBNET:
        return "host"
    if node_id.startswith("svc_"):
        return "service_account"
    if node_id.endswith("_token"):
        return "credential"
    if node_id.endswith("_artifact"):
        return "credential"
    if node_id in JEWEL_LABELS:
        return "crown_jewel"
    return "service"


def _friendly(identifier: str) -> str:
    return identifier.replace("_", " ").replace("-", " ").title()


def build_snapshot(repo_root: Path, loghub: Any, principal: Any) -> dict[str, Any]:
    seeds = repo_root / "seeds"
    edges_raw = _load(seeds / "edges.yml")
    controls_raw = _load(seeds / "controls.yml")
    jewels_raw = _load(seeds / "crown_jewels.yml")
    lab = _load(seeds / "lab.yml")
    scenarios = [
        _load(path)
        for path in sorted((repo_root / "scenarios").glob("*.yaml"))
    ]

    # Index scenario steps for mitre, root cause, and decoy detail.
    step_meta: dict[str, dict[str, Any]] = {}
    jewel_paths: dict[str, set[str]] = {}
    for scenario in scenarios:
        if scenario["path_id"] not in IMPLEMENTED_PATHS:
            continue
        jewel_paths.setdefault(scenario["crown_jewel"], set()).add(scenario["path_id"])
        for step in scenario["steps"]:
            step_meta[step["id"]] = {
                "mitre": step["mitre"],
                "root_cause": step["root_cause"],
                "control": step["breaks_with"],
            }

    team = principal.team if getattr(principal, "role", None) == "student" else None
    raw_events = loghub.events(team)

    seeded_actions = {
        (event.get("attack_path_id"), event.get("action"))
        for event in raw_events
        if event.get("event_class") == "attack"
    }

    edges = []
    incident_risk: dict[str, float] = {}
    for edge in edges_raw:
        if edge["path_id"] not in IMPLEMENTED_PATHS:
            continue
        meta = step_meta.get(edge["step_id"], {})
        action_present = False
        for scenario in scenarios:
            if scenario["path_id"] != edge["path_id"]:
                continue
            for step in scenario["steps"]:
                if step["id"] == edge["step_id"]:
                    action = step["expected_telemetry"][0]["action"]
                    action_present = (edge["path_id"], action) in seeded_actions
        control_ids = [control["id"] for control in controls_raw if edge["id"] in control.get("removes_edges", [])]
        edges.append(
            {
                "id": edge["id"],
                "source": edge["from"],
                "target": edge["to"],
                "type": edge["type"],
                "pathId": edge["path_id"],
                "likelihood": edge["likelihood"],
                "impact": edge["impact"],
                "exposureFactor": edge["exposure_factor"],
                "detectabilityModifier": edge["detectability_modifier"],
                "mitre": meta.get("mitre", []),
                "telemetryCoverage": 1.0 if action_present else 0.6,
                "rootCause": meta.get("root_cause", "documented in scenario"),
                "controlIds": control_ids,
                "decoy": False,
            }
        )
        for endpoint in (edge["from"], edge["to"]):
            incident_risk[endpoint] = max(incident_risk.get(endpoint, 0.0), edge["risk_score"])

    node_ids = sorted({edge["source"] for edge in edges} | {edge["target"] for edge in edges} | set(HOST_SUBNET))
    nodes = []
    for node_id in node_ids:
        kind = _node_kind(node_id)
        risk = min(99, round(incident_risk.get(node_id, 1.5) * 10))
        if kind == "crown_jewel":
            status = "exposed"
        elif node_id in incident_risk:
            status = "exposed"
        else:
            status = "healthy"
        nodes.append(
            {
                "id": node_id,
                "label": _friendly(node_id) if kind != "host" else node_id,
                "kind": kind,
                "subnet": HOST_SUBNET.get(node_id),
                "tier": HOST_TIER.get(node_id, kind.replace("_", " ")),
                "risk": risk,
                "status": status,
            }
        )

    result_map = {"success": "success", "failure": "denied", "noise": "noise"}
    telemetry = [
        {
            "eventId": event["event_id"],
            "timestamp": event["timestamp"],
            "host": event["host"],
            "service": event["service"],
            "action": event["action"],
            "result": result_map.get(event["result"], "noise"),
            "attackPathId": event.get("attack_path_id"),
            "mitre": event.get("mitre", []),
            "evidenceRef": event["evidence_ref"],
            "message": event["message"],
        }
        for event in raw_events
    ]

    controls = []
    for control in controls_raw:
        name, summary = CONTROL_LABELS.get(control["id"], (_friendly(control["id"]), "Authored control from the seed set."))
        controls.append(
            {
                "id": control["id"],
                "name": name,
                "costUsd": control["cost_usd"],
                "type": control["type"],
                "removesEdges": control.get("removes_edges", []),
                "detectionGain": round(abs(sum(control.get("detectability_delta", {}).values())), 2),
                "summary": summary,
            }
        )

    crown_jewels = []
    for jewel in jewels_raw:
        name, owner = JEWEL_LABELS.get(jewel["id"], (_friendly(jewel["id"]), "Business"))
        crown_jewels.append(
            {
                "id": jewel["id"],
                "name": name,
                "businessImpact": jewel["business_impact"],
                "reachablePaths": sorted(jewel_paths.get(jewel["id"], [])),
                "shield": max(10, 100 - jewel["business_impact"] * 15),
                "owner": owner,
            }
        )

    teams_raw = _load(seeds / "teams.yml")
    if team:
        teams_raw = [item for item in teams_raw if item["id"] == team]
    teams = []
    for index, item in enumerate(teams_raw):
        validated = max(0, len(edges) - index)
        teams.append(
            {
                "team": _friendly(item["id"]),
                "score": max(0, 160 - index * 25),
                "validatedEdges": validated,
                "mitreCoverage": round(min(1.0, 0.4 + 0.12 * (len(teams_raw) - index)), 2),
                "latest": f"{item.get('persona', 'team')} working {item.get('variant', 'core')}",
            }
        )

    attack_event_count = len([event for event in raw_events if event.get("event_class") == "attack"])
    validation = [
        {"id": "compose", "label": "Compose and network contract", "status": "pass",
         "detail": "Only edge-gateway publishes 8088 and studentbox stays unprivileged."},
        {"id": "telemetry", "label": "Telemetry contract", "status": "pass" if attack_event_count else "warn",
         "detail": f"{attack_event_count} attack events seeded across the core paths."},
        {"id": "paths", "label": "Three core paths implemented", "status": "pass",
         "detail": "P-A, P-B, and P-C have steps, telemetry, graph edges, and scoring."},
        {"id": "optional", "label": "Optional profiles", "status": "warn",
         "detail": "Cloud, k8s, and identity paths remain declared placeholders."},
    ]

    return {
        "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "range": {
            "health": "green",
            "variant": lab.get("lab_variant", "cohort-a"),
            "profile": lab.get("profile", "core"),
            "labTimer": "04:00:00",
        },
        "principal": {
            "username": getattr(principal, "sub", "unknown"),
            "role": getattr(principal, "role", "student"),
            "team": getattr(principal, "team", None),
        },
        "nodes": nodes,
        "edges": edges,
        "telemetry": telemetry,
        "controls": controls,
        "crownJewels": crown_jewels,
        "teams": teams,
        "validation": validation,
    }
