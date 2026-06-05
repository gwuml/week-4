import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib import request

from fastapi import FastAPI, Request
from pydantic import BaseModel


HOST = "web01"
LOG_DIR = Path(os.getenv("APEX_LOG_DIR", "/var/log/apex"))
LOGHUB_URL = os.getenv("LOGHUB_URL", "")
RUN_ID = os.getenv("APEX_RUN_ID", "local-run")
VARIANT = os.getenv("LAB_VARIANT", "cohort-a")

APP_CONFIG = {
    "service": "web01",
    "environment": "core",
    "backend": "http://app01:8000",
    "service_account": {
        "username": "svc_app",
        "password": "apex-svc-app-local",
        "scope": ["app01:session", "app01:db-artifact"],
        "note": "Training credential for the local range only.",
    },
}

SAFE_COMMANDS = {
    "id": "uid=1000(apex-web) gid=1000(apex-web) groups=1000(apex-web)",
    "whoami": "apex-web",
    "hostname": "web01",
    "uname -a": "Linux web01 6.6.0-apex #1 SMP PREEMPT_DYNAMIC x86_64 GNU/Linux",
    "cat /opt/apex/app.conf": json.dumps(APP_CONFIG, sort_keys=True),
}


class DiagnosticRequest(BaseModel):
    cmd: str
    actor: str = "student"
    attack_path_id: str = "P-A"


app = FastAPI(title="APEX web01", version="1.0.0")


def client_source(req: Request) -> str:
    forwarded = req.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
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
        "service": "diagnostics",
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
        filename = "diagnostics.jsonl" if action == "diagnostics_invoked" else "access.jsonl"
        with (path / filename).open("a", encoding="utf-8") as handle:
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


def extract_safe_command(raw: str) -> str:
    candidates = [raw]
    for marker in [";", "&&", "||", "|"]:
        if marker in raw:
            candidates.extend(part.strip() for part in raw.split(marker))
    for candidate in candidates:
        clean = " ".join(candidate.strip().split())
        if clean in SAFE_COMMANDS:
            return clean
    return "unsupported"


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy", "host": HOST}


@app.get("/")
def index() -> dict[str, Any]:
    return {
        "host": HOST,
        "purpose": "Local vulnerable web stub for APEX Range",
        "endpoints": ["/diag", "/config", "/admin"],
        "safety": "Diagnostics are simulated and whitelisted.",
    }


@app.post("/diag")
def diagnostics(payload: DiagnosticRequest, req: Request) -> dict[str, Any]:
    command = extract_safe_command(payload.cmd)
    if command == "unsupported":
        event = emit(req, "http_request", "diagnostics_invoked", "blocked", "Unsupported diagnostic command blocked", payload.attack_path_id, ["T1190"])
        return {"ok": False, "output": "command blocked by local training guardrail", "event": event}
    event = emit(req, "http_request", "diagnostics_invoked", "success", f"Controlled diagnostic command executed: {command}", payload.attack_path_id, ["T1190"])
    return {"ok": True, "command": command, "output": SAFE_COMMANDS[command], "event": event}


@app.get("/config")
def read_config(req: Request) -> dict[str, Any]:
    event = emit(req, "file_read", "config_read", "success", "Application config read exposed svc_app", "P-A", ["T1552.001"])
    return {"config": APP_CONFIG, "event": event}


@app.get("/admin")
def admin_decoy(req: Request) -> dict[str, Any]:
    event = emit(req, "http_request", "admin_decoy_touched", "denied", "Fake admin panel is a monitored dead end", "P-A", ["T1190"])
    return {"ok": False, "reason": "patched decoy", "event": event}

