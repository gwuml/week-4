#!/usr/bin/env python3
"""Create deterministic team deployment metadata for competition mode."""

from __future__ import annotations

import argparse

from apexlib import ARTIFACT_DIR, load_data, stable_digest, write_data


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", nargs="?", choices=["up", "reset", "status"], default="up")
    parser.add_argument("--team", type=int)
    parser.add_argument("--variant", default="cohort-a")
    args = parser.parse_args()
    teams_dir = ARTIFACT_DIR / "teams"
    teams_dir.mkdir(parents=True, exist_ok=True)
    if args.command == "status":
        rows = sorted(teams_dir.glob("team-*.json"))
        if not rows:
            print("no team ranges created")
        for row in rows:
            data = load_data(row)
            print(f"{data['team']} {data['variant']} {data['status']}")
        return 0
    if args.team is None:
        parser.error("--team is required for up and reset")
    team_id = f"team-{args.team}"
    out = teams_dir / f"{team_id}.json"
    if args.command == "reset":
        if out.exists():
            out.unlink()
        print(f"{team_id} reset")
        return 0
    data = {
        "team": team_id,
        "variant": args.variant,
        "compose_project": f"apex_{team_id}",
        "subnet_offset": args.team,
        "state_token": stable_digest("team-up", args.variant, team_id, 24),
        "status": "ready",
    }
    write_data(out, data)
    print(f"{team_id} ready with variant={args.variant}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
