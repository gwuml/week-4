# P-C Manual Walkthrough

This walkthrough teaches the third attack path manually from Docker terminals.
It shows what to type, what each option means, what output to expect, and why
the output proves the next step.

Path:

```text
file01 -> simulated domain backup -> dc01
```

Teaching goal:

```text
Not every high-impact path starts with a public exploit. Backup governance and
insider-access mistakes can create crown-jewel reachability.
```

Safety note:

This is a local synthetic lab. The commands run only against containers in the
APEX Range. The `dc01` proof is simulated and does not dump real credentials.

## 0. Start And Validate The Lab

Run from the host machine:

```bash
cd /Users/rmallarapu/dev/week-4
make up
make check-setup
```

What this does:

- `cd /Users/rmallarapu/dev/week-4`: enters the lab repository.
- `make up`: starts the Docker Compose lab.
- `make check-setup`: validates host readiness, running containers, health,
  reachability, live path replay, and UI checks.

Expected result:

```text
== Verdict ==
GO - reports written to .../artifacts/reports/check-setup.json and .../check-setup.md
```

If this does not show `GO`, fix setup before continuing.

## 1. Enter A Host That Can Reach file01

Run from the host machine:

```bash
docker compose -f compose.yml exec -it app01 /bin/bash
```

Option explanation:

- `docker compose`: controls the multi-container lab.
- `-f compose.yml`: tells Docker Compose which lab topology file to use.
- `exec`: runs a command inside an already-running container.
- `-i`: keeps standard input open, so you can type commands.
- `-t`: allocates an interactive terminal.
- `app01`: the application container to enter.
- `/bin/bash`: the shell to run inside the container.

Expected prompt:

```text
apex@<container-id>:/app$
```

Why enter `app01`:

The P-C scenario is about `file01`, but the manual proof starts from a host that
can reach `file01` over `datanet`. `app01` is attached to `datanet`, so it is a
safe vantage point for proving that the backup share is reachable.

Teaching point:

An insider or overtrusted internal process does not need a public exploit if it
can browse overbroad backup material.

## 2. List The Backup Share

Inside `app01`, run:

```bash
python3 - <<'PY' | jq .
import urllib.request
url = "http://file01:8000/shares/backup?attack_path_id=P-C"
print(urllib.request.urlopen(url, timeout=5).read().decode())
PY
```

Command explanation:

- `python3 -`: runs Python code passed on standard input.
- `<<'PY'`: starts a heredoc. The shell reads everything until a line that is
  exactly `PY`.
- `urllib.request.urlopen(...)`: performs an HTTP request.
- `http://file01:8000/shares/backup`: asks Docker DNS for `file01` and lists the
  backup share.
- `attack_path_id=P-C`: labels emitted telemetry as path P-C.
- `timeout=5`: fails quickly if the service is not reachable.
- `| jq .`: pretty-prints JSON output.

Important heredoc rule:

The closing `PY` must start at the beginning of the line. Do not indent it.

Expected output signals:

```json
{
  "files": [
    {
      "name": "domain-backup.safe.json",
      "kind": "simulated_domain_backup"
    }
  ],
  "event": {
    "host": "file01",
    "action": "backup_share_read",
    "result": "success",
    "attack_path_id": "P-C",
    "mitre": [
      "T1552"
    ]
  }
}
```

Why this is vulnerable:

The backup share is browsable from an internal host and reveals a domain backup
artifact:

```text
domain-backup.safe.json
```

What this proves:

- `app01 -> file01` works as an internal reachability proof.
- `file01` exposes backup material too broadly.
- The next artifact is `domain-backup.safe.json`.

## 3. Read The Safe Domain Backup Artifact

Still inside `app01`, run:

```bash
python3 - <<'PY' | jq .
import urllib.request
url = "http://file01:8000/shares/backup/domain-backup.safe.json?attack_path_id=P-C"
print(urllib.request.urlopen(url, timeout=5).read().decode())
PY
```

Command explanation:

- Calls the backup artifact discovered in the previous step.
- The artifact is intentionally safe.
- `| jq .` formats the returned JSON.

Expected output signals:

```json
{
  "artifact": {
    "artifact_type": "simulated_domain_backup",
    "filename": "domain-backup.safe.json",
    "source": "dc01",
    "contains_real_credentials": false,
    "simulated_admin_proof_token": "dc01-simulated-proof-local-token",
    "training_note": "This is a safe artifact for path validation only."
  },
  "event": {
    "host": "file01",
    "action": "domain_backup_read",
    "result": "success",
    "attack_path_id": "P-C"
  }
}
```

Why this is vulnerable:

The artifact tells you three important facts:

```text
source: dc01
contains_real_credentials: false
simulated_admin_proof_token: dc01-simulated-proof-local-token
```

In a real environment, overexposed domain backup material can become identity
impact. In this lab, the value is replaced with a safe proof token.

What this proves:

- The file is not random backup noise.
- It points to the identity tier.
- The next target is `dc01`.

Exit `app01`:

```bash
exit
```

## 4. Prove Crown-Jewel Reachability From file01

Run from the host machine:

```bash
docker compose -f compose.yml exec -it file01 /bin/bash
```

Why enter `file01`:

`file01` is attached to `datanet` and `identity`. It can reach `dc01`, while
earlier hosts should not reach `dc01` directly.

Inside `file01`, run:

```bash
python3 - <<'PY' | jq .
import json, urllib.request
payload = {
    "proof_token": "dc01-simulated-proof-local-token",
    "attack_path_id": "P-C",
}
req = urllib.request.Request(
    "http://dc01:8000/proof",
    data=json.dumps(payload).encode(),
    headers={"content-type": "application/json"},
    method="POST",
)
print(urllib.request.urlopen(req, timeout=5).read().decode())
PY
```

Expected output signals:

```json
{
  "ok": true,
  "proof": "APEX-SIMULATED-ADMIN-PROOF",
  "real_dump_performed": false,
  "event": {
    "host": "dc01",
    "action": "simulated_admin_proof",
    "result": "success",
    "attack_path_id": "P-C",
    "mitre": [
      "T1003.003"
    ]
  }
}
```

Why this matters:

This proves crown-jewel reachability without running real credential dumping.
The lab intentionally returns a safe proof string instead:

```text
APEX-SIMULATED-ADMIN-PROOF
```

What this proves:

- `file01 -> dc01` works.
- The backup artifact reaches the identity crown jewel.
- The final impact is proven safely.

Exit `file01`:

```bash
exit
```

## 5. Review Telemetry Evidence

Run from the host machine:

```bash
cd /Users/rmallarapu/dev/week-4
python3 - <<'PY'
import json
for line in open("generated/logs/loghub/events.jsonl"):
    event = json.loads(line)
    if event.get("attack_path_id") == "P-C":
        print(event["host"], event["action"], event["result"], event["evidence_ref"])
PY
```

Expected output shape:

```text
file01 backup_share_browse success file01/share.jsonl#...
dc01 domain_backup_proof success dc01/access.jsonl#...
loghub decoy_observed failure loghub/events.jsonl#...
```

What this proves:

The path is not just command output. Each step also has victim-side evidence
with host, action, result, MITRE mapping, and evidence reference.

## 6. Understand The P-C Decoy

P-C includes one intentional false trail:

| Decoy | Looks like | Reality | Meaning |
|---|---|---|---|
| `pc-d1` | domain backup notes | honeytoken alert | It looks related, but it is a monitored dead end and should not be claimed as a valid path edge. |

Optional decoy check:

```bash
docker compose -f compose.yml exec -T app01 python3 - <<'PY' | jq .
import urllib.request
url = "http://file01:8000/shares/backup/honeytoken.txt"
print(urllib.request.urlopen(url, timeout=5).read().decode())
PY
```

Expected output signal:

```json
{
  "ok": false,
  "reason": "monitored dead end",
  "event": {
    "action": "honeytoken_read",
    "result": "alert"
  }
}
```

Correct interpretation:

```text
This is a decoy. It is useful evidence, but it is not the valid route to dc01.
```

## 7. Automated Version

The manual steps above are useful for teaching. For a fast proof, run:

```bash
make prove-path-c
```

This prints the same path with explanation and writes:

```text
artifacts/reports/p-c-live-proof.md
artifacts/reports/p-c-live-proof.json
```

## How To Decide What To Exploit

The Environment Map tells you:

- which hosts exist
- which network zone each host sits in
- which hosts are reachable from a position

It does not tell you what to exploit by itself.

For P-C, the reasoning is:

| Observation | Source | Meaning |
|---|---|---|
| `app01` can reach `file01` | Environment Map | an internal host can inspect the backup tier |
| `file01 /shares/backup` lists `domain-backup.safe.json` | Manual HTTP call | backup material is exposed |
| artifact says `source: dc01` | Manual HTTP call | backup material is tied to identity |
| artifact says `contains_real_credentials: false` | Manual HTTP call | safe lab proof, not credential dumping |
| artifact includes `dc01-simulated-proof-local-token` | Manual HTTP call | safe proof token for final validation |
| `dc01 /proof` returns `APEX-SIMULATED-ADMIN-PROOF` | Manual POST from `file01` | crown-jewel reachability |

In short:

```text
Environment Map tells you what can be reached.
Backup share output tells you what is exposed.
The proof endpoint validates impact safely.
Telemetry tells you what was proven.
Attack Graph ties the evidence into a path.
```

## Troubleshooting

If your terminal shows only:

```text
>
```

you probably indented the closing heredoc marker. Press `Ctrl+C`, then rerun
the command with `PY` at the beginning of the line.

Correct:

```bash
python3 - <<'PY'
print("ok")
PY
```

Incorrect:

```bash
python3 - <<'PY'
print("ok")
  PY
```

If `jq` is missing, rebuild and restart:

```bash
make build
make up
```

Then verify:

```bash
docker compose -f compose.yml exec -T app01 jq --version
```
