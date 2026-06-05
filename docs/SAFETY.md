# Safety

APEX Range is a local teaching range. It is not a penetration testing toolkit.

## Allowed

- Deliberately vulnerable local endpoints.
- Controlled command injection in `web01`.
- Exposed local config files.
- Weak or reused simulated credentials.
- Leaked tokens and overbroad local permissions.
- Simulated domain backup artifacts.
- Simulated proof endpoints.

## Prohibited

- Real malware.
- Real credential dumping.
- Destructive payloads.
- External target exploitation.
- Public exploit weaponization.
- Stealth, evasion, or persistence tooling.
- Docker socket access from student containers.
- Privileged student containers.

## Instructor Checklist

1. Run `make doctor`.
2. Run `make seed`.
3. Run `make validate PROFILE=core`.
4. Confirm only `edge-gateway` publishes `8088`.
5. Confirm `studentbox` has no host mount except `workspace`.
6. Explain that simulated domain backup proof is a safe teaching substitute for real dumping.

## Containment Limits

Docker isolation is useful for local labs, but it is not a formal security boundary. Use Mode X on a managed central host for high-stakes assessment.
