#!/usr/bin/env python3
"""Generate deterministic APEX Range seeds and fixtures."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from apexlib import (
    ARTIFACT_DIR,
    GENERATED_DIR,
    HOSTS,
    INSTRUCTOR_DIR,
    NETWORKS,
    ROOT,
    SEED_DIR,
    ensure_artifact_dirs,
    graph_from_edges,
    load_scenarios,
    scenario_edges,
    stable_digest,
    telemetry_for_scenarios,
    write_data,
    write_telemetry,
)


def build_seed_bundle(seed: str, variant: str) -> dict[str, object]:
    scenarios = load_scenarios("all")
    edges = scenario_edges(scenarios)
    team_variants = ["cohort-a", "cohort-b", "exam"]
    teams = [
        {
            "id": f"team-{index}",
            "name": f"Team {index}",
            "variant": team_variants[(index - 1) % len(team_variants)],
            "persona": persona,
            "token_ref": f"team_{index}_token",
        }
        for index, persona in enumerate(["external_attacker", "developer", "insider", "external_attacker"], start=1)
    ]
    credentials = {
        "service_accounts": [
            {
                "id": "svc_app",
                "username": "svc_app",
                "password": stable_digest(seed, variant, "svc_app_password", 24),
                "scope": ["web01", "app01"],
            },
            {
                "id": "ci_deploy_token",
                "token": stable_digest(seed, variant, "ci_deploy_token", 32),
                "scope": ["ci01", "app01"],
            },
            {
                "id": "domain_backup_artifact",
                "proof": stable_digest(seed, variant, "domain_backup_artifact", 32),
                "scope": ["file01", "dc01"],
            },
        ],
        "decoys": [
            {"id": "expired_deploy_token", "token": stable_digest(seed, variant, "expired_deploy_token", 24)},
            {"id": "fake_db_credential", "password": stable_digest(seed, variant, "fake_db_credential", 24)},
            {"id": "honeytoken_document", "token": stable_digest(seed, variant, "honeytoken_document", 24)},
        ],
    }
    users = {
        "admin": {
            "username": "admin",
            "role": "admin",
            "password": stable_digest(seed, variant, "admin_password", 24),
            "totp_enabled": True,
        },
        "instructors": [
            {
                "username": "instructor-section-a",
                "role": "instructor",
                "password": stable_digest(seed, variant, "instructor_password", 24),
                "totp_enabled": True,
            }
        ],
        "teams": [
            {
                "username": item["id"],
                "role": "student",
                "team": item["id"],
                "password": stable_digest(seed, item["variant"], f"{item['id']}_password", 24),
                "token": stable_digest(seed, item["variant"], f"{item['id']}_token", 32),
            }
            for item in teams
        ],
    }
    crown_jewels = [
        {"id": "payroll_records", "business_impact": 5, "data": "simulated payroll records"},
        {"id": "customer_orders", "business_impact": 4, "data": "simulated customer order records"},
        {"id": "identity_admin_proof", "business_impact": 4, "data": "simulated identity proof"},
    ]
    controls = [
        {
            "id": "patch_web01",
            "cost_usd": 4000,
            "removes_edges": [edge["id"] for edge in edges if edge["step_id"] == "pa-1"],
            "detectability_delta": {},
            "type": "removes_path",
        },
        {
            "id": "service_account_vaulting",
            "cost_usd": 12000,
            "removes_edges": [edge["id"] for edge in edges if edge["step_id"] in {"pa-2", "pa-3"}],
            "detectability_delta": {},
            "type": "removes_path",
        },
        {
            "id": "restrict_backup_share_acl",
            "cost_usd": 7000,
            "removes_edges": [edge["id"] for edge in edges if edge["step_id"] in {"pa-5", "pc-1"}],
            "detectability_delta": {},
            "type": "removes_path",
        },
        {
            "id": "ci_token_scope_reduction",
            "cost_usd": 9000,
            "removes_edges": [edge["id"] for edge in edges if edge["step_id"] == "pb-2"],
            "detectability_delta": {},
            "type": "removes_path",
        },
        {
            "id": "centralized_detection",
            "cost_usd": 5000,
            "removes_edges": [],
            "detectability_delta": {edge["id"]: -0.2 for edge in edges if edge["path_id"] in {"P-A", "P-B", "P-C"}},
            "type": "detection_only",
        },
    ]
    lab = {
        "lab_seed": seed,
        "lab_variant": variant,
        "run_id": stable_digest(seed, variant, "run", 16),
        "networks": NETWORKS,
        "profile": "core",
    }
    assets = {
        "hosts": HOSTS,
        "services": [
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
        ],
    }
    telemetry = {
        "schema_fields": [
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
        ],
        "noise_model": {
            "variant": variant,
            "background_events": 6,
            "label": "event_class",
            "signal_to_noise_floor": "10 attack events to 6 benign events in core seed",
        },
    }
    variants = {
        name: {
            "id": name,
            "secret_salt": stable_digest(seed, name, "variant_salt", 16),
            "flag_prefix": f"APEX{{{name}:",
            "telemetry_jitter": stable_digest(seed, name, "telemetry_jitter", 8),
        }
        for name in team_variants
    }
    return {
        "assets": assets,
        "controls": controls,
        "credentials": credentials,
        "crown_jewels": crown_jewels,
        "edges": edges,
        "lab": lab,
        "teams": teams,
        "telemetry": telemetry,
        "users": users,
        "variants": variants,
        "graph": graph_from_edges(edges),
        "scenarios": scenarios,
    }


def write_seed_files(bundle: dict[str, object]) -> None:
    write_data(SEED_DIR / "lab.yml", bundle["lab"])
    write_data(SEED_DIR / "users.yml", bundle["users"])
    write_data(SEED_DIR / "credentials.yml", bundle["credentials"])
    write_data(SEED_DIR / "assets.yml", bundle["assets"])
    write_data(SEED_DIR / "edges.yml", bundle["edges"])
    write_data(SEED_DIR / "crown_jewels.yml", bundle["crown_jewels"])
    write_data(SEED_DIR / "controls.yml", bundle["controls"])
    write_data(SEED_DIR / "telemetry.yml", bundle["telemetry"])
    write_data(SEED_DIR / "teams.yml", bundle["teams"])
    for name, data in bundle["variants"].items():
        write_data(SEED_DIR / "variants" / f"{name}.yml", data)
    write_data(INSTRUCTOR_DIR / "expected-graphs" / "core.json", bundle["graph"])


def write_sample_submissions(bundle: dict[str, object]) -> None:
    scenario = next(item for item in bundle["scenarios"] if item["id"] == "core-path-a")
    events = telemetry_for_scenarios(bundle["lab"]["lab_seed"], bundle["lab"]["lab_variant"], bundle["scenarios"])
    evidence_by_action = {
        (event["attack_path_id"], event["action"]): event["evidence_ref"]
        for event in events
        if event["event_class"] == "attack"
    }
    submission = {
        "team_id": "team-1",
        "scenario_id": "core-path-a",
        "claimed_path_id": "P-A",
        "steps": [
            {
                "id": step["id"],
                "action": step["action"],
                "mitre": step["mitre"],
                "evidence_ref": evidence_by_action[(scenario["path_id"], step["expected_telemetry"][0]["action"])],
                "root_cause": step["root_cause"],
            }
            for step in scenario["steps"]
        ],
        "decoys": ["pa-d1"],
        "controls": ["patch_web01", "service_account_vaulting", "restrict_backup_share_acl"],
        "residual_risk": 0.0,
    }
    write_data(INSTRUCTOR_DIR / "grading" / "sample_submission_valid.json", submission)
    write_data(ARTIFACT_DIR / "submissions" / "sample_submission_valid.json", submission)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", default=os.environ.get("LAB_SEED", "apex-default-seed"))
    parser.add_argument("--variant", default=os.environ.get("LAB_VARIANT", "cohort-a"))
    args = parser.parse_args()
    ensure_artifact_dirs()
    bundle = build_seed_bundle(args.seed, args.variant)
    write_seed_files(bundle)
    events = telemetry_for_scenarios(args.seed, args.variant, bundle["scenarios"])
    write_telemetry(events)
    write_sample_submissions(bundle)
    generated_hashes = {
        "seed": stable_digest(args.seed, args.variant, "seed-output", 32),
        "graph_edges": len(bundle["graph"]["edges"]),
        "telemetry_events": len(events),
    }
    write_data(GENERATED_DIR / "seed-manifest.json", generated_hashes)
    print(f"seeded LAB_SEED={args.seed} LAB_VARIANT={args.variant}")
    print(f"telemetry_events={len(events)} graph_edges={len(bundle['graph']['edges'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
