from pathlib import Path
import json
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from apexlib import TELEMETRY_FIELDS, read_jsonl


def ensure_seeded():
    subprocess.run([sys.executable, str(ROOT / "scripts" / "seed.py")], cwd=ROOT, check=True)


def test_telemetry_has_required_fields_noise_and_attack_events():
    ensure_seeded()
    events = read_jsonl(ROOT / "generated" / "logs" / "loghub" / "events.jsonl")
    assert events
    for event in events:
        for field in TELEMETRY_FIELDS:
            assert field in event
    assert any(event.get("event_class") == "noise" for event in events)
    assert any(event.get("event_class") == "attack" for event in events)
    assert len({event["timestamp"] for event in events}) > 10


def test_expected_attack_path_telemetry_present():
    ensure_seeded()
    events = read_jsonl(ROOT / "generated" / "logs" / "loghub" / "events.jsonl")
    actions = {(event["attack_path_id"], event["action"]) for event in events}
    assert ("P-A", "diagnostics_invoked") in actions
    assert ("P-B", "build_triggered") in actions
    assert ("P-C", "backup_share_browse") in actions
