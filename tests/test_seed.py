from pathlib import Path
import hashlib
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]


def run_seed(seed="deterministic-test", variant="cohort-b"):
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "seed.py"), "--seed", seed, "--variant", variant],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def digest(paths):
    h = hashlib.sha256()
    for path in sorted(paths):
        h.update(str(path.relative_to(ROOT)).encode())
        h.update(b"\0")
        h.update(path.read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def test_seed_output_is_byte_stable_for_seed_and_variant():
    run_seed()
    first = digest(
        [
            ROOT / "seeds" / "lab.yml",
            ROOT / "seeds" / "users.yml",
            ROOT / "seeds" / "credentials.yml",
            ROOT / "seeds" / "edges.yml",
            ROOT / "generated" / "logs" / "loghub" / "events.jsonl",
            ROOT / "instructor" / "expected-graphs" / "core.json",
        ]
    )
    run_seed()
    second = digest(
        [
            ROOT / "seeds" / "lab.yml",
            ROOT / "seeds" / "users.yml",
            ROOT / "seeds" / "credentials.yml",
            ROOT / "seeds" / "edges.yml",
            ROOT / "generated" / "logs" / "loghub" / "events.jsonl",
            ROOT / "instructor" / "expected-graphs" / "core.json",
        ]
    )
    assert first == second


def test_variant_changes_secret_material():
    run_seed(seed="deterministic-test", variant="cohort-a")
    first = (ROOT / "seeds" / "credentials.yml").read_text()
    run_seed(seed="deterministic-test", variant="exam")
    second = (ROOT / "seeds" / "credentials.yml").read_text()
    assert first != second
