from fastapi.testclient import TestClient
import yaml
from pathlib import Path

from apex_api.main import SUBMISSIONS, app


client = TestClient(app)


def seeded_users() -> dict[str, tuple[str, str]]:
    seed_path = Path("seeds/users.yml")
    if not seed_path.exists():
        data = None
    else:
        with seed_path.open("r", encoding="utf-8") as handle:
            data = yaml.safe_load(handle)
    if not data:
        return {
            "admin": ("admin", "admin"),
            "instructor": ("instructor", "instructor"),
            "team1": ("team1", "team1"),
            "team2": ("team2", "team2"),
        }
    if isinstance(data, list):
        rows = data
    elif "users" in data:
        rows = data["users"]
    else:
        rows = [data["admin"], *data.get("instructors", []), *data.get("teams", [])]
    by_role = {}
    students = []
    for row in rows:
        if row["role"] == "student":
            students.append((row["username"], row["password"]))
        else:
            by_role[row["role"]] = (row["username"], row["password"])
    return {
        "admin": by_role["admin"],
        "instructor": by_role["instructor"],
        "team1": students[0],
        "team2": students[1],
    }


USERS = seeded_users()


def token(username: str, password: str) -> str:
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200
    return response.json()["access_token"]


def auth_header(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


def test_student_token_cannot_access_solution_hints_reset_or_teams() -> None:
    student = token(*USERS["team1"])
    headers = auth_header(student)

    assert client.get("/api/instructor/solution", headers=headers).status_code == 403
    assert client.get("/api/instructor/hints", headers=headers).status_code == 403
    assert client.post("/api/range/reset", headers=headers).status_code == 403
    assert client.get("/api/teams", headers=headers).status_code == 403
    assert client.post("/api/competition/start", headers=headers).status_code == 403


def test_student_cannot_read_or_grade_other_team_submission() -> None:
    SUBMISSIONS.clear()
    team2 = token(*USERS["team2"])
    team1 = token(*USERS["team1"])
    instructor = token(*USERS["instructor"])

    created = client.post(
        "/api/submissions",
        headers=auth_header(team2),
        json={"scenario_id": "core-path-c", "steps": []},
    )
    assert created.status_code == 200
    submission_id = created.json()["id"]

    blocked_read = client.get(f"/api/submissions/{submission_id}", headers=auth_header(team1))
    assert blocked_read.status_code == 403

    blocked_query = client.get("/api/submissions?team=team2", headers=auth_header(team1))
    assert blocked_query.status_code == 403

    blocked_grade = client.post(f"/api/submissions/{submission_id}/grade", headers=auth_header(team1))
    assert blocked_grade.status_code == 403

    allowed_grade = client.post(f"/api/submissions/{submission_id}/grade", headers=auth_header(instructor))
    assert allowed_grade.status_code == 200


def test_student_telemetry_is_team_scoped() -> None:
    team1 = token(*USERS["team1"])
    response = client.get("/api/telemetry/events?team=team-2", headers=auth_header(team1))
    assert response.status_code == 403

    own = client.get("/api/telemetry/events", headers=auth_header(team1))
    assert own.status_code == 200
    assert all(event["team"] in {"team-1", "team1", "all"} for event in own.json())
