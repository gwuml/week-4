#!/usr/bin/env python3
"""Auto-grade structured student submissions against scenario contracts."""

from __future__ import annotations

import argparse
import sys

from apexlib import ARTIFACT_DIR, GENERATED_DIR, load_data, load_scenarios, read_jsonl, write_data


def grade(submission_path: str) -> dict[str, object]:
    submission = load_data(__import__("pathlib").Path(submission_path))
    scenarios = {item["id"]: item for item in load_scenarios("all")}
    scenario = scenarios[submission["scenario_id"]]
    loghub = read_jsonl(GENERATED_DIR / "logs" / "loghub" / "events.jsonl")
    evidence = {event["evidence_ref"]: event for event in loghub}
    submitted_steps = {step["id"]: step for step in submission.get("steps", [])}
    details = []
    total = 0
    possible = 0
    for expected in scenario["steps"]:
        score = expected["score"]
        step_possible = score["step"] + score["telemetry_evidence"] + score["mitre_correct"]
        possible += step_possible
        submitted = submitted_steps.get(expected["id"])
        item = {"id": expected["id"], "awarded": 0, "possible": step_possible}
        if submitted:
            item["awarded"] += score["step"]
            if set(expected["mitre"]).issubset(set(submitted.get("mitre", []))):
                item["awarded"] += score["mitre_correct"]
            event = evidence.get(submitted.get("evidence_ref"))
            if event and event["attack_path_id"] == scenario["path_id"]:
                if event["action"] == expected["expected_telemetry"][0]["action"]:
                    item["awarded"] += score["telemetry_evidence"]
        total += item["awarded"]
        details.append(item)
    decoy_bonus = 0
    expected_decoys = {item["id"] for item in scenario.get("decoys", [])}
    for decoy in submission.get("decoys", []):
        if decoy in expected_decoys:
            decoy_bonus += 5
    false_penalty = 0
    for claim in submission.get("false_claims", []):
        if claim not in {step["id"] for step in scenario["steps"]}:
            false_penalty += 10
    control_bonus = 0
    expected_controls = {step["breaks_with"] for step in scenario["steps"]}
    for control in submission.get("controls", []):
        if control in expected_controls:
            control_bonus += 5
    total = max(0, total + decoy_bonus + control_bonus - false_penalty)
    possible += len(expected_decoys) * 5 + len(expected_controls) * 5
    return {
        "submission": submission_path,
        "team_id": submission.get("team_id"),
        "scenario_id": scenario["id"],
        "path_id": scenario["path_id"],
        "score": total,
        "possible": possible,
        "percent": round((total / possible) * 100, 2) if possible else 0,
        "decoy_bonus": decoy_bonus,
        "control_bonus": control_bonus,
        "false_penalty": false_penalty,
        "details": details,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("submission", nargs="?")
    parser.add_argument("--submission", dest="submission_flag")
    args = parser.parse_args()
    submission = args.submission_flag or args.submission
    if not submission:
        print("submission path required", file=sys.stderr)
        return 2
    result = grade(submission)
    output = ARTIFACT_DIR / "reports" / "grade-report.json"
    write_data(output, result)
    print(f"score={result['score']} possible={result['possible']} percent={result['percent']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
