# board-metrics/

Board metrics pack (ARR, new ARR, expansion, contraction, churn, NRR, GRR) for a fake B2B SaaS
company, built from a billing event log. Public repo: the company, customers and numbers are all made up.

## Rules
- All math happens in code. Never compute, total, or estimate a number in your head or in prose.
  Every figure you report comes from a script's output, and you paste that output.
- Read `DEFINITIONS.md` before computing or writing about any metric. Use its definitions exactly.
  If a metric depends on an OPEN item, don't pick an option: show both or ask me.
- Planted data issues get flagged, never silently fixed. The list is in the comment at the top of
  `generate_events.py`. Don't delete, merge or edit rows in `events.csv` to make a number look right;
  report the affected event_ids and how much each one moves the metric.
- Never invent data (amounts, customers, dates). If something can't be settled from the log and
  DEFINITIONS.md, flag it and tell me.

## Data
- `flag_impact.py` (run by `run.py`): what-if impact of each flag, from corrected copies of the log
  in a temp folder. Writes `output/flag_impact.csv`. Never writes `events.csv`; reported numbers don't change.
- `events.csv`: one row per billing event. Columns: event_id, customer_id, customer_name, event_date,
  event_type (new, upgrade, downgrade, cancel, reactivate), mrr_change, mrr_after, plan.
- Regenerate (from the repo root): `python3 board-metrics/generate_events.py`. This overwrites
  `events.csv`. Fixed seed, so the output is identical each time. `--show-planted` prints the
  planted event_ids; if they ever differ from the script's header comment, update the comment.
- Google Sheet source: `--source sheet` on run.py/check.py reads `pulled/events.csv`, accepted by
  `validate_pull.py` (two identical pulls, valid shape, no past row changed); output goes to `output/sheet/`.
  `compare_logs.py` is the one-time proof that the Sheet matched events.csv. The pull steps are in the
  `billing-sheet-pull` skill. Never write to the Sheet.
- Approving a real correction to a past row: `preview_change.py PULL` (read-only, anyone may run it)
  shows the changed cells, every month's ARR/NRR/GRR that moves (reported -> new), flags created or
  cleared, and whether the customer's later rows still add up (HALF-FIXED / DOES NOT ADD UP warnings).
  `approve.py` (owner only, in their own terminal) approves one cell: exact event_id, column, old,
  new, a reason, `--accept-warnings` if the preview warns, and a typed confirmation from a real
  terminal. It appends to `approvals/approvals.jsonl` (who = git config user.name, when, why, effect,
  the pull's file name and sha256; never a full path). That log is gitignored and stays local;
  `approvals/example.jsonl` is a made-up entry showing the shape.
  `validate_pull.py` lets a changed cell through only with an entry for that exact pull, and stops if
  any log line it accepted before was edited or removed.
  **Claude never runs approve.py and never writes to `approvals/`.** Deny rules in
  `.claude/settings.local.json` block `Bash(*approve.py*)` and Edit/Write on `approvals/**`.
  **Limits:** this prevents accidental self-approval, not deliberate tampering. The deny rules match
  command text and tool paths, so a shell command that writes the log another way, a simulated
  terminal, or an edit to `validate_pull.py`/`approve.py` would get past them. The terminal check is
  not proof of a person: `tests/sheet_pull_tests.py` (T17/T18) already drives approve.py on a pty
  and gets an approval, on a temp copy only. The log has no signatures. Since the real log is
  gitignored, `git diff` no longer shows it; what catches tampering is review of the scripts and
  settings in `git diff`, and any change to them must be reported.
- Stdlib Python only so far. Data runs Jan 2025 to Nov 2026, ~150 customers, no future dates.
