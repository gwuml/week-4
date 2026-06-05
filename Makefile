PROFILE ?= core
PATH ?= P-A
TEAM ?= 1
VARIANT ?= cohort-a
SESSION ?= 01
FORMAT ?= open-hunt
SUBMISSION ?= artifacts/submissions/sample_submission_valid.json
PYTHON ?= $(shell if [ -x .venv/bin/python ]; then echo .venv/bin/python; else echo python3; fi)

.PHONY: doctor compose-check docs-check prose-check seed build up down reset reset-scores validate attack-check attack-check-live prove-path prove-path-a prove-path-b prove-path-c logs-check ui-check check-setup decks teleprompter demo demo-screencast lesson team-up reset-team teams-status competition-start scoreboard converge report grade export-grades package-student student test clean

doctor:
	$(PYTHON) scripts/doctor.py

compose-check:
	$(PYTHON) scripts/doctor.py

docs-check:
	$(PYTHON) scripts/validate.py --docs-only

prose-check:
	$(PYTHON) scripts/doctor.py

seed:
	$(PYTHON) scripts/seed.py

build:
	docker compose -f compose.yml $(if $(filter full,$(PROFILE)),-f compose.identity.yml -f compose.telemetry.yml -f compose.cloud.yml -f compose.k8s.yml,) build

up:
	docker compose -f compose.yml $(if $(filter full,$(PROFILE)),-f compose.identity.yml -f compose.telemetry.yml -f compose.cloud.yml -f compose.k8s.yml,) up -d

down:
	docker compose -f compose.yml down

reset:
	$(PYTHON) scripts/reset.py --profile $(PROFILE)

reset-scores:
	$(PYTHON) scripts/reset.py --scores-only

validate:
	$(PYTHON) scripts/validate.py --profile $(PROFILE)

attack-check:
	$(PYTHON) scripts/replay_attack.py --profile $(PROFILE)

attack-check-live:
	$(PYTHON) scripts/replay_attack.py --profile $(PROFILE) --live

prove-path:
	$(PYTHON) scripts/prove_path.py --path $(PATH)

prove-path-a:
	$(PYTHON) scripts/prove_path.py --path P-A

prove-path-b:
	$(PYTHON) scripts/prove_path.py --path P-B

prove-path-c:
	$(PYTHON) scripts/prove_path.py --path P-C

logs-check:
	$(PYTHON) scripts/validate.py --profile $(PROFILE) --logs-only

ui-check:
	npm run test:ui

check-setup:
	$(PYTHON) scripts/check_setup.py --profile $(PROFILE) $(if $(filter 1,$(SKIP_UI)),--skip-ui,) $(if $(filter 1,$(SKIP_LIVE)),--skip-live,)

decks:
	$(PYTHON) scripts/render_decks.py

teleprompter:
	$(PYTHON) scripts/render_decks.py --teleprompter --session $(SESSION)

demo:
	$(PYTHON) scripts/demonstrate.py --with-screencast

demo-screencast:
	node scripts/demo_screencast.mjs --url http://localhost:8088

lesson:
	$(PYTHON) scripts/demonstrate.py --skip-screencast

team-up:
	$(PYTHON) scripts/team_up.py up --team $(TEAM) --variant $(VARIANT)

reset-team:
	$(PYTHON) scripts/team_up.py reset --team $(TEAM)

teams-status:
	$(PYTHON) scripts/team_up.py status

competition-start:
	$(PYTHON) scripts/scoreboard.py start --format $(FORMAT)

scoreboard:
	$(PYTHON) scripts/scoreboard.py open

converge:
	$(PYTHON) scripts/scoreboard.py converge

report:
	$(PYTHON) scripts/export_reports.py

grade:
	$(PYTHON) scripts/grade_submission.py --submission $(SUBMISSION)

export-grades:
	$(PYTHON) scripts/grade_submission.py --export

package-student:
	$(PYTHON) scripts/package_student.py

student:
	docker compose -f compose.yml exec studentbox /bin/sh

test:
	$(PYTHON) -m pytest

clean:
	$(PYTHON) scripts/reset.py --clean
