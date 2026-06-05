# Troubleshooting

## Range Will Not Start

- Run `make doctor` and fix host readiness failures first.
- Confirm Docker has enough CPU, memory, and disk.
- Confirm only `edge-gateway` publishes host port `8088`.
- Run `make down`, then `make up PROFILE=core`.

## Login or Role Problems

- Rerun `make seed` for local teaching only if class state can be reset.
- Confirm the account belongs to the intended team.
- A student receiving 403 on instructor routes is expected behavior.

## Telemetry Looks Empty

- Run `make attack-check PROFILE=core` to generate replay evidence.
- Open Telemetry Explorer and clear filters.
- Check that benign noise and attack events are both present.
- Verify evidence references point to loghub normalized events, not local guesses.

## Decks Do Not Render

- Run `make decks` from the repository root.
- Confirm reveal.js assets are available in the teaching build image or local toolchain.
- Open `decks/session-NN/index.html` directly only for review. Use the Makefile target for official exports.

## Competition Score Looks Wrong

- Confirm the format is `open-hunt` or `assigned-paths`.
- Check whether the team submitted a false claim penalty.
- Validate that the evidence reference exists and matches the claimed step.
- Remember that speed bonuses do not override precision penalties.

## Reset Expectations

`make reset` restores enterprise state but preserves submissions, grades, team progress, and scoreboard. Use `make reset-scores` only when you intentionally wipe competition and grading state.
