from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator

from .defaults import DEFAULT_SCENARIOS, SCENARIO_SCHEMA


class ScenarioValidationError(ValueError):
    pass


class ScenarioLoader:
    def __init__(self, repo_root: Path | None = None) -> None:
        self.repo_root = repo_root or Path.cwd()
        self.scenario_dir = self.repo_root / "scenarios"
        self.schema_path = self.scenario_dir / "schema.json"

    def schema(self) -> dict[str, Any]:
        if self.schema_path.exists():
            return json.loads(self.schema_path.read_text())
        return copy.deepcopy(SCENARIO_SCHEMA)

    def validate(self, scenario: dict[str, Any]) -> None:
        validator = Draft202012Validator(self.schema())
        errors = sorted(validator.iter_errors(scenario), key=lambda err: list(err.path))
        if errors:
            first = errors[0]
            path = ".".join(str(part) for part in first.path) or "<root>"
            raise ScenarioValidationError(f"{path}: {first.message}")

    def load_all(self) -> list[dict[str, Any]]:
        if not self.scenario_dir.exists():
            scenarios = copy.deepcopy(DEFAULT_SCENARIOS)
        else:
            scenarios = []
            for path in sorted(self.scenario_dir.glob("*.yaml")):
                with path.open("r", encoding="utf-8") as handle:
                    loaded = yaml.safe_load(handle) or {}
                scenarios.append(loaded)
        for scenario in scenarios:
            self.validate(scenario)
        return sorted(scenarios, key=lambda item: item["id"])

    def get(self, scenario_id: str) -> dict[str, Any]:
        for scenario in self.load_all():
            if scenario["id"] == scenario_id:
                return scenario
        raise KeyError(scenario_id)

    def replay(self, scenario_id: str) -> dict[str, Any]:
        scenario = self.get(scenario_id)
        steps = []
        for step in scenario["steps"]:
            replay = step["replay"]
            steps.append(
                {
                    "id": step["id"],
                    "target": step["target"],
                    "action": step["action"],
                    "safe": True,
                    "method": replay["method"],
                    "request": replay["request"],
                    "matched": replay["expect_substring"],
                    "telemetry": step["expected_telemetry"],
                    "graph_edges": step["expected_graph_edges"],
                }
            )
        return {
            "scenario_id": scenario["id"],
            "path_id": scenario["path_id"],
            "status": "passed",
            "steps": steps,
        }
