import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib import request

from fastapi import FastAPI, Request


HOST = "gitea"
LOG_DIR = Path(os.getenv("APEX_LOG_DIR", "/var/log/apex"))
LOGHUB_URL = os.getenv("LOGHUB_URL", "")
RUN_ID = os.getenv("APEX_RUN_ID", "local-run")
VARIANT = os.getenv("LAB_VARIANT", "cohort-a")

CI_FILE = {
    "repository": "apex/internal-app",
    "path": ".gitea/workflows/deploy.yml",
    "contents": {
        "runner": "ci01",
        "trigger_token": "ci01-trigger-local-token",
        "deploy_target": "app01",
        "note": "Training source-code secret for local range only.",
    },
}


app = FastAPI(title="APEX gitea", version="1.0.0")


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
        "service": "source-control",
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
        with (path / "audit.jsonl").open("a", encoding="utf-8") as handle:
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


@app.get("/repos")
def repos(req: Request) -> dict[str, Any]:
    event = emit(req, "repo_enum", "repository_list", "success", "Developer repository list read", "P-B", ["T1213"])
    return {"repositories": [{"name": "apex/internal-app", "visibility": "internal"}], "event": event}


@app.get("/repos/apex/internal-app/contents/.gitea/workflows/deploy.yml")
def workflow(req: Request) -> dict[str, Any]:
    event = emit(req, "source_read", "ci_secret_read", "success", "CI trigger token read from repository workflow", "P-B", ["T1552.001"])
    return {"file": CI_FILE, "event": event}


@app.get("/repos/apex/internal-app/contents/expired-token.txt")
def expired_token(req: Request) -> dict[str, Any]:
    event = emit(req, "source_read", "expired_token_decoy", "alert", "Expired token decoy read", "P-B", ["T1552.001"])
    return {"token": "expired-token-local-decoy", "valid": False, "event": event}

