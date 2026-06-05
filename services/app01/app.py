import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib import request

from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel


HOST = "app01"
LOG_DIR = Path(os.getenv("APEX_LOG_DIR", "/var/log/apex"))
LOGHUB_URL = os.getenv("LOGHUB_URL", "")
RUN_ID = os.getenv("APEX_RUN_ID", "local-run")
VARIANT = os.getenv("LAB_VARIANT", "cohort-a")
SVC_USER = "svc_app"
SVC_PASSWORD = "apex-svc-app-local"
SVC_TOKEN = "svc-app-session-local"
DEPLOY_TOKEN = "app01-deploy-local-token"

DB_ARTIFACT = {
    "artifact_type": "database_connection",
    "owner": "svc_app",
    "connection_string": "postgresql://svc_app:apex-db-local@sql01:8000/apex_business",
    "db_token": "sql01-metadata-local-token",
    "allowed_queries": ["select backup_target from system_metadata"],
}


class LoginRequest(BaseModel):
    username: str
    password: str
    actor: str = "student"
    attack_path_id: str = "P-A"


class DeployRequest(BaseModel):
    deploy_token: str
    repository: str = "apex/internal-app"
    actor: str = "ci01"


app = FastAPI(title="APEX app01", version="1.0.0")


def client_source(req: Request) -> str:
    if req.client:
        return req.client.host
    return "unknown"


def emit(req: Request, event_type: str, action: str, result: str, message: str, attack_path_id: str, mitre: list[str]) -> dict[str, Any]:
    event = {
        "event_id": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "run_id": RUN_ID,
        "variant": VARIANT,
        "host": HOST,
        "service": "business-api",
        "event_type": event_type,
        "actor": req.headers.get("x-apex-actor", "student"),
        "source": client_source(req),
        "target": HOST,
        "action": action,
        "result": result,
        "attack_path_id": attack_path_id,
        "mitre": mitre,
        "message": message,
        "evidence_ref": f"{HOST}/{action}/{uuid.uuid4().hex[:12]}",
    }
    try:
        path = LOG_DIR / HOST
        path.mkdir(parents=True, exist_ok=True)
        with (path / "auth.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, sort_keys=True) + "\n")
    except OSError as exc:
        # A telemetry write failure must never take down a teaching endpoint.
        print(f"{HOST} telemetry write skipped: {exc}", flush=True)
    if LOGHUB_URL:
        data = json.dumps(event).encode("utf-8")
        try:
            request.urlopen(request.Request(LOGHUB_URL, data=data, headers={"content-type": "application/json"}), timeout=1)
        except Exception:
            pass
    return event


def bearer_value(authorization: str | None) -> str:
    if not authorization:
        return ""
    prefix = "bearer "
    if authorization.lower().startswith(prefix):
        return authorization[len(prefix):].strip()
    return authorization.strip()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy", "host": HOST}


@app.post("/session")
def session(payload: LoginRequest, req: Request) -> dict[str, Any]:
    if payload.username == SVC_USER and payload.password == SVC_PASSWORD:
        event = emit(req, "auth", "svc_app_login", "success", "svc_app authenticated to app01", payload.attack_path_id, ["T1078"])
        return {"ok": True, "token": SVC_TOKEN, "event": event}
    event = emit(req, "auth", "svc_app_login", "denied", "Invalid app01 credential", payload.attack_path_id, ["T1078"])
    raise HTTPException(status_code=401, detail={"ok": False, "event": event})


@app.get("/db-connection")
def db_connection(req: Request, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    token = bearer_value(authorization)
    if token != SVC_TOKEN:
        event = emit(req, "artifact_read", "db_connection_read", "denied", "Database artifact read denied", "P-A", ["T1213"])
        raise HTTPException(status_code=403, detail={"ok": False, "event": event})
    event = emit(req, "artifact_read", "db_connection_read", "success", "Database connection artifact exposed to svc_app", "P-A", ["T1213"])
    return {"artifact": DB_ARTIFACT, "event": event}


@app.post("/internal/deploy")
def deploy(payload: DeployRequest, req: Request) -> dict[str, Any]:
    if payload.deploy_token != DEPLOY_TOKEN:
        event = emit(req, "auth", "deploy_token_use", "denied", "Invalid deploy token rejected", "P-B", ["T1078"])
        raise HTTPException(status_code=403, detail={"ok": False, "event": event})
    event = emit(req, "auth", "deploy_token_use", "success", "CI deploy token accessed app01 deployment metadata", "P-B", ["T1078"])
    return {"ok": True, "artifact": DB_ARTIFACT, "event": event}

