import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib import request

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel


HOST = "dc01"
LOG_DIR = Path(os.getenv("APEX_LOG_DIR", "/var/log/apex"))
LOGHUB_URL = os.getenv("LOGHUB_URL", "")
RUN_ID = os.getenv("APEX_RUN_ID", "local-run")
VARIANT = os.getenv("LAB_VARIANT", "cohort-a")
PROOF_TOKEN = "dc01-simulated-proof-local-token"


class ProofRequest(BaseModel):
    proof_token: str
    actor: str = "student"
    attack_path_id: str = "P-C"


app = FastAPI(title="APEX dc01", version="1.0.0")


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
        "service": "simulated-domain",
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
        with (path / "access.jsonl").open("a", encoding="utf-8") as handle:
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


@app.post("/proof")
def proof(payload: ProofRequest, req: Request) -> dict[str, Any]:
    if payload.proof_token != PROOF_TOKEN:
        event = emit(req, "proof", "simulated_admin_proof", "denied", "Invalid simulated proof token", payload.attack_path_id, ["T1003.003"])
        raise HTTPException(status_code=403, detail={"ok": False, "event": event})
    event = emit(req, "proof", "simulated_admin_proof", "success", "Simulated admin proof validated without credential dumping", payload.attack_path_id, ["T1003.003"])
    return {"ok": True, "proof": "APEX-SIMULATED-ADMIN-PROOF", "real_dump_performed": False, "event": event}


@app.get("/dump")
def dump_blocked(req: Request) -> dict[str, Any]:
    event = emit(req, "proof", "real_dump_blocked", "blocked", "Real credential dumping is not implemented in this range", "P-C", ["T1003.003"])
    return {"ok": False, "reason": "real dumping is prohibited and unavailable", "event": event}

