import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib import request

from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel


HOST = "sql01"
LOG_DIR = Path(os.getenv("APEX_LOG_DIR", "/var/log/apex"))
LOGHUB_URL = os.getenv("LOGHUB_URL", "")
RUN_ID = os.getenv("APEX_RUN_ID", "local-run")
VARIANT = os.getenv("LAB_VARIANT", "cohort-a")
DB_TOKEN = "sql01-metadata-local-token"

BACKUP_METADATA = {
    "database": "apex_business",
    "backup_target": "file01",
    "backup_share": "backup",
    "artifact": "domain-backup.safe.json",
    "relationship": "nightly backup export",
}


class QueryRequest(BaseModel):
    query: str
    db_token: str | None = None
    actor: str = "student"
    attack_path_id: str = "P-A"


app = FastAPI(title="APEX sql01", version="1.0.0")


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
        "service": "metadata-db",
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
        with (path / "query.jsonl").open("a", encoding="utf-8") as handle:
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


def token_from_header(authorization: str | None) -> str:
    if not authorization:
        return ""
    if authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return authorization.strip()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy", "host": HOST}


@app.post("/query")
def query(payload: QueryRequest, req: Request, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    token = payload.db_token or token_from_header(authorization)
    if token != DB_TOKEN:
        event = emit(req, "query", "metadata_query", "denied", "Invalid database token", payload.attack_path_id, ["T1213"])
        raise HTTPException(status_code=403, detail={"ok": False, "event": event})
    normalized = " ".join(payload.query.lower().split())
    if "backup" not in normalized and "system_metadata" not in normalized:
        event = emit(req, "query", "metadata_query", "blocked", "Only training metadata queries are available", payload.attack_path_id, ["T1213"])
        return {"ok": False, "rows": [], "event": event}
    event = emit(req, "query", "metadata_query", "success", "Metadata query exposed file01 backup relationship", payload.attack_path_id, ["T1213"])
    return {"ok": True, "rows": [BACKUP_METADATA], "event": event}


@app.get("/metadata")
def metadata(req: Request, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    token = token_from_header(authorization)
    if token != DB_TOKEN:
        event = emit(req, "query", "metadata_query", "denied", "Invalid database token", "P-A", ["T1213"])
        raise HTTPException(status_code=403, detail={"ok": False, "event": event})
    event = emit(req, "query", "metadata_query", "success", "Metadata endpoint exposed file01 backup relationship", "P-A", ["T1213"])
    return {"metadata": BACKUP_METADATA, "event": event}

