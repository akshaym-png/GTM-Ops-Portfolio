---
name: billing-sheet-pull
description: Use when asked to refresh board metrics from the Google Sheet billing export ("pull the Sheet", "run board metrics from the Sheet", "--source sheet"). Pulls the Sheet twice through the Google Drive connector, gates the pull with board-metrics/validate_pull.py, then runs run.py and check.py with --source sheet. Read-only on the Sheet.
---

# Billing Sheet pull

Read `board-metrics/CLAUDE.md` first: its rules apply (all math in code, never edit `events.csv`, never invent data).

## Which Sheet
`board-metrics/pulled/source.json` (gitignored) holds `file_id`. If it's missing, stop and ask. Don't search Drive for a likely match.

## Tools
Read only, all on that one file id: Drive `list_file_revisions`, Drive `download_file_content`; optionally Sheets `get_values` (header row) and `get_spreadsheet` (tabs). Never call a write tool. The project's local settings deny them, and a denied call is not something to work around.

## Steps
1. `list_file_revisions(file_id)` and note the latest revision id (rev_before).
2. `download_file_content(file_id, exportMimeType="text/csv")` twice. The harness saves each export to a file and names the path. Use those paths as they are. Never retype or rebuild rows. If an export comes back inline instead of as a saved file, stop and tell the user.
   Don't pass `revisionId`: the connector says pinned downloads are "not yet supported".
3. `list_file_revisions(file_id)` again and note rev_after.
4. From the repo root:
   `.venv/bin/python board-metrics/validate_pull.py PULL_A PULL_B --file-id <id> --rev-before <r1> --rev-after <r2>`
   - exit 1: bad pull (pulls differ, revision moved, or a header/value problem named by cell). Stop and paste the output. Don't fix the Sheet or the file.
   - exit 2: a past row changed or disappeared without an approval. Run `.venv/bin/python board-metrics/preview_change.py PULL_A`, paste the gate output and the full preview, and stop for the user to decide. New rows alone are fine.
     Never run `approve.py` and never write to `board-metrics/approvals/`, even in auto mode: approving is the user's, in their own terminal. After they approve, pull again from step 1.
   - exit 0: the pull is accepted into `board-metrics/pulled/events.csv`.
5. `.venv/bin/python board-metrics/run.py --source sheet`, then `.venv/bin/python board-metrics/check.py --source sheet`. Paste the full check output. Any FAIL means stop. In check (c), flags are reported but not required on this source.

Results are in `board-metrics/output/sheet/`. `output/` and `events.csv` are not touched.

Not part of this skill: `compare_logs.py`, a one-time setup proof that the Sheet matched events.csv.
