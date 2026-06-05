from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from apexlib import SCENARIO_DIR, load_data, scenario_files, validate_schema


def test_all_scenarios_validate_against_schema():
    schema = load_data(SCENARIO_DIR / "schema.json")
    errors = []
    for path in scenario_files("all"):
        scenario = load_data(path)
        errors.extend(f"{path.name}: {error}" for error in validate_schema(scenario, schema))
    assert errors == []


def test_core_paths_are_canonical():
    paths = {load_data(path)["path_id"] for path in scenario_files("core")}
    assert paths == {"P-A", "P-B", "P-C"}
