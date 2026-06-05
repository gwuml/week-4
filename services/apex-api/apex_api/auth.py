from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path
from typing import Any

import yaml
from fastapi import Depends, Header, HTTPException, status
from pydantic import BaseModel


class Account(BaseModel):
    username: str
    password: str
    role: str
    team: str | None = None


class Principal(BaseModel):
    sub: str
    role: str
    team: str | None = None
    exp: int


class AuthService:
    def __init__(self, repo_root: Path | None = None, secret: str | None = None) -> None:
        self.repo_root = repo_root or Path.cwd()
        self.secret = (secret or os.getenv("APEX_JWT_SECRET") or os.getenv("APEX_AUTH_SECRET") or "apex-dev-secret").encode()
        self.accounts = {account.username: account for account in self._load_accounts()}

    def _load_accounts(self) -> list[Account]:
        seed_path = self.repo_root / "seeds" / "users.yml"
        if seed_path.exists():
            data = yaml.safe_load(seed_path.read_text()) or {}
            if isinstance(data, list):
                rows = data
            elif "users" in data:
                rows = data["users"]
            else:
                rows = []
                if isinstance(data.get("admin"), dict):
                    rows.append(data["admin"])
                rows.extend(data.get("instructors", []))
                rows.extend(data.get("teams", []))
            return [
                Account(
                    username=row["username"],
                    password=row.get("password", row.get("password_hash", "")),
                    role=row["role"],
                    team=row.get("team"),
                )
                for row in rows
            ]
        return [
            Account(username="admin", password="admin", role="admin"),
            Account(username="instructor", password="instructor", role="instructor"),
            Account(username="team1", password="team1", role="student", team="team1"),
            Account(username="team2", password="team2", role="student", team="team2"),
        ]

    def login(self, username: str, password: str) -> str:
        account = self.accounts.get(username)
        if not account or not self._verify_password(account.password, password):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid credentials")
        now = int(time.time())
        claims = {
            "sub": account.username,
            "role": account.role,
            "team": account.team,
            "iat": now,
            "exp": now + 8 * 60 * 60,
            "nonce": secrets.token_hex(8),
        }
        return self._sign({"alg": "HS256", "typ": "APEX"}, claims)

    def verify(self, token: str) -> Principal:
        try:
            if not token or token.count(".") != 2:
                raise ValueError("malformed token")
            header_b64, payload_b64, sig_b64 = token.split(".")
            signing_input = f"{header_b64}.{payload_b64}".encode()
            expected = hmac.new(self.secret, signing_input, hashlib.sha256).digest()
            actual = self._b64decode(sig_b64)
            if not hmac.compare_digest(expected, actual):
                raise ValueError("signature mismatch")
            payload = json.loads(self._b64decode(payload_b64))
            if int(payload["exp"]) < int(time.time()):
                raise ValueError("expired")
            return Principal(**payload)
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid token") from exc

    def _sign(self, header: dict[str, Any], payload: dict[str, Any]) -> str:
        header_b64 = self._b64encode(json.dumps(header, sort_keys=True, separators=(",", ":")).encode())
        payload_b64 = self._b64encode(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode())
        signing_input = f"{header_b64}.{payload_b64}".encode()
        signature = self._b64encode(hmac.new(self.secret, signing_input, hashlib.sha256).digest())
        return f"{header_b64}.{payload_b64}.{signature}"

    def _verify_password(self, stored: str, supplied: str) -> bool:
        if stored.startswith("sha256:"):
            digest = hmac.new(self.secret, supplied.encode(), hashlib.sha256).hexdigest()
            return hmac.compare_digest(stored, f"sha256:{digest}")
        return hmac.compare_digest(stored, supplied)

    @staticmethod
    def _b64encode(data: bytes) -> str:
        return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

    @staticmethod
    def _b64decode(data: str) -> bytes:
        padding = "=" * (-len(data) % 4)
        return base64.urlsafe_b64decode(data + padding)


auth_service = AuthService()


def get_principal(authorization: str | None = Header(default=None)) -> Principal:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="missing bearer token")
    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="empty bearer token")
    return auth_service.verify(token)


def require_roles(*roles: str):
    def dependency(principal: Principal = Depends(get_principal)) -> Principal:
        if principal.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")
        return principal

    return dependency


def require_any(principal: Principal = Depends(get_principal)) -> Principal:
    return principal


def assert_team_access(principal: Principal, team: str | None) -> str | None:
    if principal.role == "student":
        if team and _compact_team(team) != _compact_team(principal.team):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")
        return principal.team
    return team


def _compact_team(team: str | None) -> str | None:
    return team.replace("-", "") if team else team
