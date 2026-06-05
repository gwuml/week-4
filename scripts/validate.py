#!/usr/bin/env python3
"""Validate APEX Range scenarios, seed files, and generated telemetry."""

from __future__ import annotations

import argparse
import sys

from apexlib import (
    GENERATED_DIR,
    ROOT,
    SCENARIO_DIR,
    SEED_DIR,
    TELEMETRY_FIELDS,
    ValidationError,
    graph_from_edges,
    load_data,
    read_jsonl,
    scenario_edges,
    scenario_files,
    validate_schema,
    validate_telemetry_event,
    write_data,
)


def validate_docs() -> list[str]:
    errors = []
    required = [
        "ARCHITECTURE.md",
        "VALIDATION.md",
        "SAFETY.md",
        "COURSE_CONTENT.md",
        "STUDENT_GUIDE.md",
        "INSTRUCTOR_GUIDE.md",
        "RUBRIC.md",
        "COMPETITION.md",
    ]
    for name in required:
        if not (ROOT / "docs" / name).exists():
            errors.append(f"missing docs/{name}")
    sessions = sorted((ROOT / "docs" / "sessions").glob("session-*.md"))
    questions = sorted((ROOT / "docs" / "question-banks").glob("module-*.yml"))
    if len(sessions) != 14:
        errors.append(f"expected 14 session runbooks, found {len(sessions)}")
    if len(questions) != 16:
        errors.append(f"expected 16 question banks, found {len(questions)}")
    return errors


def validate_scenarios(profile: str) -> list[str]:
    schema = load_data(SCENARIO_DIR / "schema.json")
    errors: list[str] = []
    for path in scenario_files("all"):
        data = load_data(path)
        if profile not in {"all", data["profile"]} and data["profile"] != "core":
            continue
        errors.extend(f"{path.name}: {error}" for error in validate_schema(data, schema))
        for step in data["steps"]:
            for telemetry in step["expected_telemetry"]:
                if not telemetry["file"].endswith(".jsonl"):
                    errors.append(f"{path.name}: {step['id']} telemetry file must be jsonl")
    return errors


def validate_seed_files() -> list[str]:
    required = [
        "lab.yml",
        "users.yml",
        "credentials.yml",
        "assets.yml",
        "edges.yml",
        "crown_jewels.yml",
        "controls.yml",
        "telemetry.yml",
        "teams.yml",
    ]
    errors = []
    for name in required:
        path = SEED_DIR / name
        if not path.exists():
            errors.append(f"missing seed file {path}")
        else:
            load_data(path)
    if (SEED_DIR / "edges.yml").exists():
        expected = graph_from_edges(load_data(SEED_DIR / "edges.yml"))
        actual = load_data(ROOT / "instructor" / "expected-graphs" / "core.json")
        if expected != actual:
            errors.append("expected graph does not match seed edges")
    return errors


def validate_telemetry() -> list[str]:
    errors = []
    loghub = GENERATED_DIR / "logs" / "loghub" / "events.jsonl"
    if not loghub.exists():
        return ["missing generated loghub telemetry"]
    events = read_jsonl(loghub)
    if not events:
        return ["loghub telemetry is empty"]
    noise = 0
    attack = 0
    for event in events:
        errors.extend(validate_telemetry_event(event))
        if event.get("event_class") == "noise":
            noise += 1
        if event.get("event_class") == "attack":
            attack += 1
    if noise == 0:
        errors.append("telemetry has no benign noise")
    if attack == 0:
        errors.append("telemetry has no attack events")
    timestamps = [event["timestamp"] for event in events]
    if len(set(timestamps)) < len(events) // 2:
        errors.append("telemetry timestamps are not realistically spaced")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", default="core")
    parser.add_argument("--write-report", action="store_true")
    parser.add_argument("--logs-only", action="store_true")
    parser.add_argument("--docs-only", action="store_true")
    args = parser.parse_args()
    try:
        errors = []
        if args.docs_only:
            errors.extend(validate_docs())
        elif args.logs_only:
            errors.extend(validate_telemetry())
        else:
            errors.extend(validate_scenarios(args.profile))
            errors.extend(validate_seed_files())
            errors.extend(validate_telemetry())
            errors.extend(validate_docs())
    except ValidationError as exc:
        errors = [str(exc)]
    report = {
        "profile": args.profile,
        "ok": not errors,
        "errors": errors,
        "telemetry_fields": TELEMETRY_FIELDS,
    }
    if args.write_report:
        write_data(ROOT / "artifacts" / "reports" / "validation.json", report)
    if errors:
        for error in errors:
            print(f"ERROR {error}", file=sys.stderr)
        return 1
    print(f"validation ok for profile={args.profile}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
