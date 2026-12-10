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
- Stdlib Python only so far. Data runs Jan 2025 to Nov 2026, ~150 customers, no future dates.
