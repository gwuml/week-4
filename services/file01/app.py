import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib import request

from fastapi import FastAPI, Request


HOST = "file01"
LOG_DIR = Path(os.getenv("APEX_LOG_DIR", "/var/log/apex"))
LOGHUB_URL = os.getenv("LOGHUB_URL", "")
RUN_ID = os.getenv("APEX_RUN_ID", "local-run")
VARIANT = os.getenv("LAB_VARIANT", "cohort-a")

DOMAIN_BACKUP = {
    "artifact_type": "simulated_domain_backup",
    "filename": "domain-backup.safe.json",
    "source": "dc01",
    "contains_real_credentials": False,
    "simulated_admin_proof_token": "dc01-simulated-proof-local-token",
    "training_note": "This is a safe artifact for path validation only.",
}


app = FastAPI(title="APEX file01", version="1.0.0")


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
        "service": "backup-share",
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
        with (path / "share.jsonl").open("a", encoding="utf-8") as handle:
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


@app.get("/shares")
def shares(req: Request, attack_path_id: str = "P-C") -> dict[str, Any]:
    event = emit(req, "share_enum", "share_list", "success", "Overbroad backup share listed", attack_path_id, ["T1083"])
    return {"shares": [{"name": "backup", "access": "readable", "path": "/shares/backup"}], "event": event}


@app.get("/shares/backup")
def backup_share(req: Request, attack_path_id: str = "P-C") -> dict[str, Any]:
    event = emit(req, "share_read", "backup_share_read", "success", "Backup share contents listed", attack_path_id, ["T1552"])
    return {"files": [{"name": "domain-backup.safe.json", "kind": "simulated_domain_backup"}], "event": event}


@app.get("/shares/backup/domain-backup.safe.json")
def domain_backup(req: Request, attack_path_id: str = "P-C") -> dict[str, Any]:
    event = emit(req, "file_read", "domain_backup_read", "success", "Simulated domain backup artifact read", attack_path_id, ["T1003.003"])
    return {"artifact": DOMAIN_BACKUP, "event": event}


@app.get("/shares/backup/honeytoken.txt")
def honeytoken(req: Request) -> dict[str, Any]:
    event = emit(req, "file_read", "honeytoken_read", "alert", "Honeytoken document touched", "P-C", ["T1552"])
    return {"ok": False, "reason": "monitored dead end", "event": event}
