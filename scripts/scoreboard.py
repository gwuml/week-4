#!/usr/bin/env python3
"""Build and display deterministic scoreboard state."""

from __future__ import annotations

import argparse

from apexlib import ARTIFACT_DIR, load_data, write_data


def build_scoreboard() -> dict[str, object]:
    reports = sorted((ARTIFACT_DIR / "reports").glob("grade-report*.json"))
    teams = {}
    for report_path in reports:
        report = load_data(report_path)
        team = report.get("team_id") or "unknown"
        teams.setdefault(team, 0)
        teams[team] += int(report.get("score", 0))
    rows = [
        {"team_id": team, "score": score, "rank": index + 1}
        for index, (team, score) in enumerate(sorted(teams.items(), key=lambda item: (-item[1], item[0])))
    ]
    return {"teams": rows, "updated_by": "scripts/scoreboard.py"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", nargs="?", choices=["status", "write", "start", "open", "converge"], default="write")
    parser.add_argument("--format", default="open-hunt")
    args = parser.parse_args()
    board = build_scoreboard()
    if args.command == "start":
        board["competition_state"] = "running"
        board["format"] = args.format
    elif args.command == "converge":
        board["competition_state"] = "converged"
        board["convergence"] = "team subgraphs merged"
    elif args.command == "open":
        board["competition_state"] = board.get("competition_state", "ready")
        board["url"] = "http://localhost:8088/arena"
    if args.command in {"write", "start", "open", "converge"}:
        write_data(ARTIFACT_DIR / "reports" / "scoreboard.json", board)
    for row in board["teams"]:
        print(f"{row['rank']} {row['team_id']} {row['score']}")
    if not board["teams"]:
        print("scoreboard empty")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
