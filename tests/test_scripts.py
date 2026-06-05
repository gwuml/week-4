from pathlib import Path
import json
import subprocess
import sys
import zipfile


ROOT = Path(__file__).resolve().parents[1]


def run_script(*args):
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / args[0]), *args[1:]],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def test_validate_and_replay_write_attack_paths():
    run_script("seed.py")
    run_script("validate.py", "--profile", "core", "--write-report")
    run_script("replay_attack.py", "--profile", "core")
    output = ROOT / "artifacts" / "attack_paths.json"
    assert output.exists()
    data = json.loads(output.read_text())
    assert data["ok"] is True
    assert {path["path_id"] for path in data["paths"]} == {"P-A", "P-B", "P-C"}


def test_grade_sample_submission_scores_expected_points():
    run_script("seed.py")
    submission = ROOT / "instructor" / "grading" / "sample_submission_valid.json"
    run_script("grade_submission.py", str(submission))
    report = json.loads((ROOT / "artifacts" / "reports" / "grade-report.json").read_text())
    assert report["team_id"] == "team-1"
    assert report["score"] == 140
    assert report["possible"] == 160


def test_student_package_excludes_instructor_and_seed_material():
    run_script("seed.py")
    run_script("package_student.py")
    package = ROOT / "artifacts" / "student-package" / "apex-range-student.zip"
    assert package.exists()
    with zipfile.ZipFile(package) as archive:
        names = archive.namelist()
    assert not any(name.startswith("instructor/") for name in names)
    assert not any(name.startswith("seeds/") for name in names)
    assert any(name.startswith("scenarios/") for name in names)


def test_report_diagram_deck_team_and_scoreboard_scripts():
    run_script("seed.py")
    run_script("export_reports.py")
    run_script("render_diagrams.py")
    run_script("render_decks.py")
    run_script("team_up.py", "--team", "3", "--variant", "cohort-a")
    run_script("scoreboard.py", "write")
    assert (ROOT / "artifacts" / "reports" / "range-validation-report.pdf").exists()
    assert (ROOT / "artifacts" / "diagrams" / "attack-path-a.svg").exists()
    assert (ROOT / "artifacts" / "decks" / "session-01.pdf").exists()
    assert (ROOT / "artifacts" / "teams" / "team-3.json").exists()
    assert (ROOT / "artifacts" / "reports" / "scoreboard.json").exists()
