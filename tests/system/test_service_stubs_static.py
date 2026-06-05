from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OWNED_SERVICES = [
    "edge-gateway",
    "studentbox",
    "web01",
    "app01",
    "sql01",
    "file01",
    "dc01",
    "gitea",
    "ci01",
]
TELEMETRY_FILES = {
    "web01": ["diagnostics.jsonl", "access.jsonl"],
    "app01": ["auth.jsonl"],
    "sql01": ["query.jsonl"],
    "file01": ["share.jsonl"],
    "dc01": ["access.jsonl"],
    "gitea": ["audit.jsonl"],
    "ci01": ["build.jsonl"],
}


def test_owned_service_scaffolds_exist() -> None:
    for service in OWNED_SERVICES:
        service_dir = ROOT / "services" / service
        assert service_dir.is_dir()
        assert (service_dir / "Dockerfile").is_file()


def test_victim_services_emit_expected_log_files() -> None:
    for service, files in TELEMETRY_FILES.items():
        app_file = ROOT / "services" / service / "app.py"
        text = app_file.read_text(encoding="utf-8")
        for filename in files:
            assert filename in text
        assert "event_id" in text
        assert "evidence_ref" in text


def test_studentbox_cli_is_manual_only() -> None:
    cli = (ROOT / "services" / "studentbox" / "apex.py").read_text(encoding="utf-8")
    assert "record-step" in cli
    assert "submit" in cli
    assert "scoreboard" in cli
    assert "history" not in cli.lower()


def test_dc01_has_only_simulated_proof() -> None:
    app_file = (ROOT / "services" / "dc01" / "app.py").read_text(encoding="utf-8")
    assert "real_dump_performed" in app_file
    assert "real_dump_blocked" in app_file
    assert "subprocess" not in app_file


def test_no_authored_em_dash_in_owned_files() -> None:
    text_suffixes = {".py", ".txt", ".md", ".yml", ".yaml", ".json", ".html", ".css", ".js", ".ts", ".tsx", ""}
    em_dash = chr(0x2014)
    for service in OWNED_SERVICES:
        for path in (ROOT / "services" / service).rglob("*"):
            if path.is_file() and path.suffix in text_suffixes:
                assert em_dash not in path.read_text(encoding="utf-8")
