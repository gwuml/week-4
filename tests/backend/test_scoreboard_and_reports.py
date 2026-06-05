from pathlib import Path

from graph_engine import GraphEngine
from report_engine import ReportGenerator
from scoreboard import Scoreboard


def test_score_validation_is_deterministic() -> None:
    submission = {
        "team": "team1",
        "scenario_id": "core-path-a",
        "steps": [
            {"id": "pa-1", "mitre": ["T1190"], "evidence_ref": "pa-1-evidence"},
            {"id": "pa-2", "mitre": ["T1552.001"], "evidence_ref": "pa-2-evidence"},
            {"id": "pa-3", "mitre": ["T1078"], "evidence_ref": "pa-3-evidence"},
            {"id": "pa-4", "mitre": ["T1213"], "evidence_ref": "pa-4-evidence"},
            {"id": "pa-5", "mitre": ["T1552"], "evidence_ref": "pa-5-evidence"},
            {"id": "pa-6", "mitre": ["T1003.003"], "evidence_ref": "pa-6-evidence"},
        ],
        "decoys": ["pa-d1"],
        "claimed_path_decoys": [],
        "controls": ["patch_web01"],
    }
    board = Scoreboard()

    first = board.score_submission(submission)
    second = board.score_submission(submission)

    assert first == second
    assert first["total"] > 0
    assert any(detail["status"] == "dead_end_identified" for detail in first["details"])


def test_false_claim_penalty_is_deterministic() -> None:
    submission = {
        "team": "team1",
        "scenario_id": "core-path-a",
        "steps": [],
        "claimed_path_decoys": ["pa-d1"],
    }
    scored = Scoreboard().score_submission(submission)
    assert scored["total"] == -15


def test_report_generation_writes_html_and_valid_pdf_header(tmp_path) -> None:
    generator = ReportGenerator(tmp_path)
    result = generator.generate(
        "unit-report",
        {"title": "Executive Brief", "Situation": "Telemetry validated.", "Residual Risk": 12.5},
    )

    html_path = Path(result["html"])
    pdf_path = Path(result["pdf"])
    assert html_path.exists()
    assert "Executive Brief" in html_path.read_text(encoding="utf-8")
    assert pdf_path.read_bytes().startswith(b"%PDF-1.4")


def test_graph_control_bonus_has_stable_reduction() -> None:
    simulation = GraphEngine().simulate_controls(["restrict_backup_share"])
    assert simulation["risk_reduction"] == GraphEngine().simulate_controls(["restrict_backup_share"])["risk_reduction"]
