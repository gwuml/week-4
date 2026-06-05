from __future__ import annotations

from typing import Any

from graph_engine import GraphEngine
from loghub import LogHub
from scenario_engine import ScenarioLoader


class Scoreboard:
    def __init__(
        self,
        scenario_loader: ScenarioLoader | None = None,
        loghub: LogHub | None = None,
        graph_engine: GraphEngine | None = None,
    ) -> None:
        self.scenarios = scenario_loader or ScenarioLoader()
        self.loghub = loghub or LogHub()
        self.graph = graph_engine or GraphEngine()

    def score_submission(self, submission: dict[str, Any]) -> dict[str, Any]:
        scenario = self.scenarios.get(submission["scenario_id"])
        expected_steps = {step["id"]: step for step in scenario["steps"]}
        total = 0
        details = []
        claimed_decoys = set(submission.get("decoys", []))
        valid_decoys = {decoy["id"]: decoy for decoy in scenario.get("decoys", [])}
        for claim in sorted(submission.get("steps", []), key=lambda item: item["id"]):
            expected = expected_steps.get(claim["id"])
            if expected is None:
                details.append({"id": claim["id"], "points": 0, "status": "unknown_step"})
                continue
            points = int(expected["score"]["step"])
            if set(claim.get("mitre", [])) == set(expected["mitre"]):
                points += int(expected["score"]["mitre_correct"])
            evidence_ref = claim.get("evidence_ref", "")
            expected_actions = {item["action"] for item in expected["expected_telemetry"]}
            if any(self.loghub.has_evidence(evidence_ref, action, submission.get("team")) for action in expected_actions):
                points += int(expected["score"]["telemetry_evidence"])
            details.append({"id": claim["id"], "points": points, "status": "validated"})
            total += points
        for decoy_id in sorted(claimed_decoys):
            decoy = valid_decoys.get(decoy_id)
            if decoy:
                total += 5
                details.append({"id": decoy_id, "points": 5, "status": "dead_end_identified"})
            else:
                total -= 10
                details.append({"id": decoy_id, "points": -10, "status": "invalid_decoy"})
        for bad in sorted(submission.get("claimed_path_decoys", [])):
            penalty = int(valid_decoys.get(bad, {}).get("penalty_if_claimed_as_path", 10))
            total -= penalty
            details.append({"id": bad, "points": -penalty, "status": "decoy_claimed_as_path"})
        controls = submission.get("controls", [])
        if controls:
            simulation = self.graph.simulate_controls(controls)
            if simulation["paths_after"] < simulation["paths_before"]:
                bonus = min(20, int(simulation["risk_reduction"]))
                total += bonus
                details.append({"id": "controls", "points": bonus, "status": "reduced_risk"})
        return {
            "team": submission.get("team"),
            "scenario_id": submission["scenario_id"],
            "total": total,
            "details": details,
        }

    def arena_view(self, submissions: list[dict[str, Any]]) -> dict[str, Any]:
        scores: dict[str, int] = {}
        for submission in submissions:
            scored = self.score_submission(submission)
            team = scored["team"] or "unknown"
            scores[team] = scores.get(team, 0) + scored["total"]
        return {
            "standings": [
                {"team": team, "score": score}
                for team, score in sorted(scores.items(), key=lambda item: (-item[1], item[0]))
            ]
        }
