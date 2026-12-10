# CLAUDE.md

Public portfolio of BizOps / GTM ops builds. Everything here is visible to anyone on GitHub.

## Layout
- `fetch_users.py`: warm-up script; calls a public API, stdlib only, needs network.
- `crm-cleanup-loop/`: fake CRM cleanup driven by a check script, plus DuckDB reporting and a constrained DB load.
- `demo-fit-check/`: n8n workflow export (form → Apollo → score → Sheet → Slack approval). Runs in n8n, not locally.
- `.venv/`: holds DuckDB for the SQL/DB scripts. Gitignored, as is `*.duckdb`.

## Run and verify (from repo root)
CRM cleanup (stdlib Python, no venv):
- `python3 crm-cleanup-loop/check.py`: the referee. Read-only. Must end `10 of 10 checks pass. needs_review rows: 9`.
- `python3 crm-cleanup-loop/clean.py`: rewrites `crm/*.csv` and `reports/`. Idempotent.
- `python3 crm-cleanup-loop/generate_data.py`: RESETS the CRM to the planted mess and wipes the clean state. Only run when asked.

SQL reporting and DB (use the venv):
- `.venv/bin/python crm-cleanup-loop/run.py`: runs every `sql/q*.sql` plus `sql/checks/*.sql`.
- `.venv/bin/python crm-cleanup-loop/build_db.py`: rebuilds `crm.duckdb` from scratch. Run before the next two.
- `.venv/bin/python crm-cleanup-loop/check_db.py`: must print 4 PASS (exit 0).
- `.venv/bin/python crm-cleanup-loop/prove_db.py`: all 3 bad inserts must be REJECTED by the DB.

Board metrics (use the venv):
- `.venv/bin/python board-metrics/run.py`: runs `sql/flags.sql`, `bridge.sql` and `retention.sql`, prints each, writes `board-metrics/output/*.csv`, then runs `flag_impact.py` (what-if impact of each data flag, `output/flag_impact.csv`).
- `.venv/bin/python board-metrics/check.py`: the referee. Read-only. Must exit 0 (every check PASS).
- Sheet source (`billing-sheet-pull` skill): `validate_pull.py` gates a pull from the Google Sheet into `board-metrics/pulled/` (gitignored); then `run.py --source sheet` and `check.py --source sheet` (output in `output/sheet/`). Tests: `.venv/bin/python board-metrics/tests/sheet_pull_tests.py`, must exit 0.

Demo fit check:
- `python3 -m json.tool demo-fit-check/workflow.json > /dev/null`: the only local check; it confirms the export still parses.

`fetch_users.py`: `python3 fetch_users.py`.

## Rules
- **Never invent or guess data.** No made-up amounts, accounts, emails, owners or account links. If something can't be fixed from the data and the rules, flag it for review (in the CRM, `crm/needs_review.csv` with a reason) and tell me. Never delete records to make a check pass.
- **Session notes:** at the start of a session, read `NOTES.md` if it exists. Before you hand back at the end of a task, update it. It's gitignored and stays private.
- **Never `git push` without asking me first.** Don't commit unless I ask.
- **After any change, run the relevant check and paste its full output.** Not a summary, and "it passes" doesn't count. If you touched more than one build, run each build's check. If something fails, say so and show it.
- **Report anything I didn't ask for.** If you change code, data, settings or numbers beyond the request (tuning a parameter, rerunning with different inputs, fixing something on the side), list each change in your hand-back with what changed (old → new) and why. This includes changes you make and then keep between runs.
- No credentials in `workflow.json` or anywhere else. n8n credentials get added in n8n after import.

## Where things live (read these, don't copy them here)
- CRM business rules, valid stages, owner-by-region map, review issue codes: `crm-cleanup-loop/RULES.md`
- `/goal` stop condition and why each guardrail exists: `crm-cleanup-loop/GOAL.md`
- What each of the 10 checks tests: `crm-cleanup-loop/check.py`
- CRM data: `crm-cleanup-loop/crm/` (accounts, contacts, deals, needs_review); report in `crm-cleanup-loop/reports/`
- DB schema and constraints: the `CREATE TABLE` statements in `crm-cleanup-loop/build_db.py`
- Reporting queries: `crm-cleanup-loop/sql/`; their reconciliation checks: `crm-cleanup-loop/sql/checks/`
- Sheet columns and n8n credential setup: `demo-fit-check/README.md`
- Board metrics pack (billing event log, metric definitions, planted data issues, its own rules): `board-metrics/` (start with `board-metrics/CLAUDE.md`)
- Board commentary skill (one-page CFO write-up of the board metrics): `.claude/skills/board-commentary/`
- Project write-ups and results: each folder's `README.md`; project index: root `README.md`
