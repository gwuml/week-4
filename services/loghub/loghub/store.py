from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any


class LogHub:
    def __init__(self, repo_root: Path | None = None) -> None:
        self.repo_root = repo_root or Path.cwd()
        self.log_root = self.repo_root / "generated" / "logs"

    def events(self, team: str | None = None) -> list[dict[str, Any]]:
        loaded = self._read_generated()
        events = loaded if loaded else self._seeded_events()
        if team:
            allowed = self._team_aliases(team)
            events = [event for event in events if event.get("team") in allowed]
        return sorted(events, key=lambda event: (event["timestamp"], event["source"], event["action"]))

    def timeline(self, team: str | None = None) -> list[dict[str, Any]]:
        return [
            {
                "timestamp": event["timestamp"],
                "source": event["source"],
                "event_type": event["event_type"],
                "action": event["action"],
                "label": event.get("label", "attack"),
            }
            for event in self.events(team)
        ]

    def has_evidence(self, evidence_ref: str, action: str | None = None, team: str | None = None) -> bool:
        for event in self.events(team):
            refs = {
                str(event.get("id", "")),
                str(event.get("event_id", "")),
                str(event.get("evidence_ref", "")),
            }
            if evidence_ref in refs and (action is None or event["action"] == action):
                return True
        return False

    @staticmethod
    def _team_aliases(team: str) -> set[str]:
        compact = team.replace("-", "")
        aliases = {team, compact, "all"}
        if compact.startswith("team") and compact[4:].isdigit():
            aliases.add(f"team-{compact[4:]}")
        return aliases

    def _read_generated(self) -> list[dict[str, Any]]:
        if not self.log_root.exists():
            return []
        events = []
        for path in sorted(self.log_root.rglob("*.jsonl")):
            source = str(path.relative_to(self.log_root))
            with path.open("r", encoding="utf-8") as handle:
                for line in handle:
                    if not line.strip():
                        continue
                    event = json.loads(line)
                    event.setdefault("source", source)
                    event.setdefault("id", f"{source}:{len(events) + 1}")
                    event.setdefault("team", "all")
                    events.append(event)
        return events

    def _seeded_events(self) -> list[dict[str, Any]]:
        base = datetime(2026, 1, 10, 14, 0, tzinfo=UTC)
        rows = [
            ("noise-1", "web01/access.jsonl", "http_request", "health_check", "noise", "all"),
            ("pa-1-evidence", "web01/diagnostics.jsonl", "http_request", "diagnostics_invoked", "attack", "team1"),
            ("noise-2", "app01/auth.jsonl", "auth", "routine_login", "noise", "all"),
            ("pa-2-evidence", "web01/access.jsonl", "file_read", "config_read", "attack", "team1"),
            ("pa-3-evidence", "app01/auth.jsonl", "auth", "svc_app_login", "attack", "team1"),
            ("pa-4-evidence", "sql01/query.jsonl", "database_query", "metadata_query", "attack", "team1"),
            ("pa-5-evidence", "file01/share.jsonl", "file_read", "backup_read", "attack", "team1"),
            ("pa-6-evidence", "dc01/proof.jsonl", "proof", "simulated_admin_proof", "attack", "team1"),
            ("pb-1-evidence", "gitea/repo.jsonl", "repository_read", "config_read", "attack", "team1"),
            ("pb-2-evidence", "ci01/deploy.jsonl", "ci_deploy", "app01_deploy", "attack", "team1"),
            ("pb-3-evidence", "sql01/query.jsonl", "database_query", "customer_records_query", "attack", "team1"),
            ("pc-1-evidence", "file01/share.jsonl", "file_read", "backup_read", "attack", "team2"),
            ("noise-3", "sql01/query.jsonl", "database_query", "inventory_query", "noise", "all"),
        ]
        events = []
        for offset, (event_id, source, event_type, action, label, team) in enumerate(rows):
            events.append(
                {
                    "id": event_id,
                    "timestamp": (base + timedelta(seconds=offset * 37)).isoformat(),
                    "source": source,
                    "event_type": event_type,
                    "action": action,
                    "label": label,
                    "team": team,
                    "message": f"{action} observed on {source}",
                }
            )
        return events
