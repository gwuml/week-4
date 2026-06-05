import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib import request

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel


HOST = "ci01"
LOG_DIR = Path(os.getenv("APEX_LOG_DIR", "/var/log/apex"))
LOGHUB_URL = os.getenv("LOGHUB_URL", "")
RUN_ID = os.getenv("APEX_RUN_ID", "local-run")
VARIANT = os.getenv("LAB_VARIANT", "cohort-a")
TRIGGER_TOKEN = "ci01-trigger-local-token"


class RunJobRequest(BaseModel):
    trigger_token: str
    repository: str = "apex/internal-app"
    actor: str = "developer"


app = FastAPI(title="APEX ci01", version="1.0.0")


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
        "service": "ci-runner",
        "event_type": event_type,
        "actor": req.headers.get("x-apex-actor", "developer"),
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
        with (path / "build.jsonl").open("a", encoding="utf-8") as handle:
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


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy", "host": HOST}


@app.get("/jobs")
def jobs(req: Request) -> dict[str, Any]:
    event = emit(req, "ci_enum", "job_list", "success", "CI job list read", "P-B", ["T1213"])
    return {"jobs": [{"id": "deploy-internal-app", "target": "app01"}], "event": event}


@app.post("/jobs/deploy-internal-app/run")
def run_job(payload: RunJobRequest, req: Request) -> dict[str, Any]:
    if payload.trigger_token != TRIGGER_TOKEN:
        event = emit(req, "ci_job", "deploy_job_run", "denied", "Invalid CI trigger token", "P-B", ["T1078"])
        raise HTTPException(status_code=403, detail={"ok": False, "event": event})
    event = emit(req, "ci_job", "deploy_job_run", "success", "CI job exposed app01 deploy token", "P-B", ["T1059"])
    return {
        "ok": True,
        "job": "deploy-internal-app",
        "app01_deploy_token": "app01-deploy-local-token",
        "target": "http://app01:8000/internal/deploy",
        "event": event,
    }

