import pytest

from scenario_engine import ScenarioLoader, ScenarioValidationError


def test_default_scenarios_validate_and_replay() -> None:
    loader = ScenarioLoader()
    scenarios = loader.load_all()

    scenario_ids = {scenario["id"] for scenario in scenarios}
    assert {"core-path-a", "core-path-b", "core-path-c"}.issubset(scenario_ids)

    replay = loader.replay("core-path-a")
    assert replay["status"] == "passed"
    assert replay["path_id"] == "P-A"
    assert replay["steps"][0]["safe"] is True
    assert replay["steps"][0]["telemetry"][0]["action"] == "diagnostics_invoked"


def test_invalid_scenario_fails_json_schema_validation(tmp_path) -> None:
    scenario_dir = tmp_path / "scenarios"
    scenario_dir.mkdir()
    (scenario_dir / "broken.yaml").write_text(
        """
id: broken
name: Broken
path_id: P-Z
profile: core
persona: external_attacker
entry: studentbox
crown_jewel: payroll_records
difficulty: 9
steps: []
crown_jewel_value: 5
""",
        encoding="utf-8",
    )

    with pytest.raises(ScenarioValidationError):
        ScenarioLoader(tmp_path).load_all()
