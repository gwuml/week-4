from __future__ import annotations

import sys
import os
import uuid
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field

SERVICE_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = SERVICE_ROOT.parent
for service_name in ["scenario-engine", "graph-engine", "loghub", "scoreboard", "report-engine"]:
    service_path = SERVICE_ROOT / service_name
    if str(service_path) not in sys.path:
        sys.path.insert(0, str(service_path))

from graph_engine import GraphEngine
from loghub import LogHub
from report_engine import ReportGenerator
from scenario_engine import ScenarioLoader, ScenarioValidationError
from scoreboard import Scoreboard

from .auth import Principal, assert_team_access, auth_service, require_any, require_roles
from .snapshot import build_snapshot


class LoginRequest(BaseModel):
    username: str
    password: str


class SubmissionStep(BaseModel):
    id: str
    mitre: list[str] = Field(default_factory=list)
    evidence_ref: str | None = None


class SubmissionRequest(BaseModel):
    scenario_id: str
    team: str | None = None
    steps: list[SubmissionStep] = Field(default_factory=list)
    decoys: list[str] = Field(default_factory=list)
    claimed_path_decoys: list[str] = Field(default_factory=list)
    controls: list[str] = Field(default_factory=list)


class ControlSimulationRequest(BaseModel):
    selected_controls: list[str] = Field(default_factory=list)
    budget_usd: int | None = None


class ReportRequest(BaseModel):
    title: str = "APEX Range Report"
    team: str | None = None
    sections: dict[str, Any] = Field(default_factory=dict)


app = FastAPI(title="APEX Range API", version="0.1.0")
scenarios = ScenarioLoader(REPO_ROOT)
graph_engine = GraphEngine(REPO_ROOT)
loghub = LogHub(REPO_ROOT)
scoreboard = Scoreboard(scenarios, loghub, graph_engine)
reports = ReportGenerator(REPO_ROOT)
SUBMISSIONS: dict[str, dict[str, Any]] = {}
COMPETITION = {"state": "stopped", "format": None}


@app.post("/api/auth/login")
def login(request: LoginRequest) -> dict[str, Any]:
    token = auth_service.login(request.username, request.password)
    principal = auth_service.verify(token)
    return {"access_token": token, "token_type": "bearer", "role": principal.role, "team": principal.team}


@app.get("/api/auth/me")
def me(principal: Principal = Depends(require_any)) -> dict[str, Any]:
    return {"username": principal.sub, "role": principal.role, "team": principal.team}


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/ui/snapshot")
def ui_snapshot(principal: Principal = Depends(require_any)) -> dict[str, Any]:
    return build_snapshot(REPO_ROOT, loghub, principal)


@app.get("/api/range/status")
def range_status(principal: Principal = Depends(require_any)) -> dict[str, Any]:
    return {"status": "ready", "mode": "local", "user": principal.sub}


@app.post("/api/range/validate")
def range_validate(principal: Principal = Depends(require_roles("instructor", "admin"))) -> dict[str, Any]:
    try:
        loaded = scenarios.load_all()
    except ScenarioValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    return {"status": "passed", "scenarios": len(loaded), "graph_edges": len(graph_engine.serialize()["edges"])}


@app.post("/api/range/reset")
def range_reset(principal: Principal = Depends(require_roles("instructor", "admin"))) -> dict[str, str]:
    return {"status": "reset_queued", "requested_by": principal.sub}


@app.get("/api/scenarios")
def list_scenarios(principal: Principal = Depends(require_any)) -> list[dict[str, Any]]:
    return [
        {
            "id": scenario["id"],
            "name": scenario["name"],
            "path_id": scenario["path_id"],
            "profile": scenario["profile"],
            "difficulty": scenario["difficulty"],
        }
        for scenario in scenarios.load_all()
    ]


@app.get("/api/scenarios/{scenario_id}")
def get_scenario(scenario_id: str, principal: Principal = Depends(require_any)) -> dict[str, Any]:
    try:
        scenario = scenarios.get(scenario_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="scenario not found") from exc
    return scenario


@app.post("/api/replay/{scenario_id}")
def replay_scenario(scenario_id: str, principal: Principal = Depends(require_any)) -> dict[str, Any]:
    try:
        return scenarios.replay(scenario_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="scenario not found") from exc


@app.get("/api/graph")
def graph(principal: Principal = Depends(require_any)) -> dict[str, Any]:
    return graph_engine.serialize()


@app.get("/api/graph/paths")
def graph_paths(principal: Principal = Depends(require_any)) -> list[dict[str, Any]]:
    return graph_engine.paths()


@app.get("/api/graph/centrality")
def graph_centrality(principal: Principal = Depends(require_any)) -> dict[str, float]:
    return graph_engine.centrality()


@app.post("/api/graph/control-simulation")
def control_simulation(
    request: ControlSimulationRequest, principal: Principal = Depends(require_any)
) -> dict[str, Any]:
    return graph_engine.simulate_controls(request.selected_controls, budget_usd=request.budget_usd)


@app.get("/api/telemetry/events")
def telemetry_events(
    team: str | None = Query(default=None), principal: Principal = Depends(require_any)
) -> list[dict[str, Any]]:
    allowed_team = assert_team_access(principal, team)
    return loghub.events(allowed_team)


@app.get("/api/telemetry/timeline")
def telemetry_timeline(
    team: str | None = Query(default=None), principal: Principal = Depends(require_any)
) -> list[dict[str, Any]]:
    allowed_team = assert_team_access(principal, team)
    return loghub.timeline(allowed_team)


@app.get("/api/mitre/techniques")
def mitre_techniques(principal: Principal = Depends(require_any)) -> list[dict[str, str]]:
    return [
        {"id": "T1190", "name": "Exploit Public Facing Application"},
        {"id": "T1552.001", "name": "Credentials In Files"},
        {"id": "T1078", "name": "Valid Accounts"},
        {"id": "T1213", "name": "Data From Information Repositories"},
        {"id": "T1003.003", "name": "NTDS simulated proof"},
    ]


@app.post("/api/reports/generate")
def generate_report(request: ReportRequest, principal: Principal = Depends(require_any)) -> dict[str, str]:
    team = assert_team_access(principal, request.team)
    report_id = f"report-{uuid.uuid4().hex[:12]}"
    payload = {"title": request.title, "team": team, **request.sections}
    return reports.generate(report_id, payload)


@app.get("/api/reports/{report_id}")
def get_report(report_id: str, principal: Principal = Depends(require_any)) -> dict[str, str]:
    base = reports.report_root / report_id
    html_path = base.with_suffix(".html")
    pdf_path = base.with_suffix(".pdf")
    json_path = base.with_suffix(".json")
    if not html_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="report not found")
    return {"id": report_id, "html": str(html_path), "pdf": str(pdf_path), "json": str(json_path)}


@app.get("/api/submissions")
def list_submissions(
    team: str | None = Query(default=None), principal: Principal = Depends(require_any)
) -> list[dict[str, Any]]:
    allowed_team = assert_team_access(principal, team)
    rows = list(SUBMISSIONS.values())
    if principal.role == "student":
        rows = [row for row in rows if row["team"] == allowed_team]
    elif allowed_team:
        rows = [row for row in rows if row["team"] == allowed_team]
    return sorted(rows, key=lambda row: row["id"])


@app.post("/api/submissions")
def create_submission(request: SubmissionRequest, principal: Principal = Depends(require_any)) -> dict[str, Any]:
    team = assert_team_access(principal, request.team) or request.team or principal.team
    submission = request.model_dump()
    submission["id"] = f"sub-{uuid.uuid4().hex[:12]}"
    submission["team"] = team
    submission["submitted_by"] = principal.sub
    SUBMISSIONS[submission["id"]] = submission
    return submission


@app.get("/api/submissions/{submission_id}")
def get_submission(submission_id: str, principal: Principal = Depends(require_any)) -> dict[str, Any]:
    submission = SUBMISSIONS.get(submission_id)
    if not submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="submission not found")
    assert_team_access(principal, submission.get("team"))
    return submission


@app.post("/api/submissions/{submission_id}/grade")
def grade_submission(
    submission_id: str, principal: Principal = Depends(require_roles("instructor", "admin"))
) -> dict[str, Any]:
    submission = SUBMISSIONS.get(submission_id)
    if not submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="submission not found")
    return scoreboard.score_submission(submission)


@app.get("/api/teams")
def teams(principal: Principal = Depends(require_roles("instructor", "admin"))) -> list[dict[str, str]]:
    return [
        {"id": "team1", "name": "Team 1"},
        {"id": "team2", "name": "Team 2"},
    ]


@app.get("/api/scoreboard")
def scoreboard_view(principal: Principal = Depends(require_any)) -> dict[str, Any]:
    if principal.role == "student":
        submissions = [row for row in SUBMISSIONS.values() if row.get("team") == principal.team]
    else:
        submissions = list(SUBMISSIONS.values())
    return scoreboard.arena_view(submissions)


@app.post("/api/competition/start")
def competition_start(
    format: str = "open-hunt", principal: Principal = Depends(require_roles("instructor", "admin"))
) -> dict[str, Any]:
    COMPETITION.update({"state": "running", "format": format})
    return COMPETITION


@app.get("/api/competition/state")
def competition_state(principal: Principal = Depends(require_any)) -> dict[str, Any]:
    return COMPETITION


@app.post("/api/competition/converge")
def competition_converge(principal: Principal = Depends(require_roles("instructor", "admin"))) -> dict[str, str]:
    COMPETITION["state"] = "converged"
    return {"status": "converged"}


@app.get("/api/instructor/hints")
def instructor_hints(principal: Principal = Depends(require_roles("instructor", "admin"))) -> dict[str, Any]:
    if os.getenv("APEX_MODE", "").upper() == "X":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="not found")
    return {
        "hints": [
            {"scenario_id": "core-path-a", "tier": 1, "text": "Start with diagnostics telemetry."}
        ]
    }


@app.get("/api/instructor/solution")
def instructor_solution(principal: Principal = Depends(require_roles("instructor", "admin"))) -> dict[str, Any]:
    if os.getenv("APEX_MODE", "").upper() == "X":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="not found")
    return {
        "solution": {
            "core-path-a": ["studentbox", "web01", "app01", "sql01", "file01", "dc01"]
        }
    }
