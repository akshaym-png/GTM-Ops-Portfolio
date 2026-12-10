"""Approve one changed cell in a Sheet pull so validate_pull.py lets it through. For the human
owner only, run in your own terminal. Claude must never run it (it's on the deny list in
.claude/settings.local.json, and it needs a typed confirmation from a real terminal).

    .venv/bin/python board-metrics/approve.py PULL --event-id E00002 --column mrr_change \
        --old 900 --new 1400 --reason "why this is a real correction" [--accept-warnings]

Refuses, and appends nothing, unless every one of these holds, in this order:
  1. --reason is not blank
  2. PULL passes the shape check, and the cell really changed: --old is the value in the last
     accepted pull (pulled/events.csv) and --new is the value in PULL
  3. it isn't already approved for this exact pull
  4. the preview (preview_change.py, printed here) has no warnings, or --accept-warnings is given
  5. stdin and stdout are a terminal, /dev/tty opens, and you type the event_id at the prompt
Then it appends one JSON line to approvals/approvals.jsonl: what changed, why, who (git config
user.name), when (UTC), the pull's file name (no folder) and sha256, and the preview's effect on
the numbers. The real log is gitignored; approvals/example.jsonl shows the shape.
The log is append-only: this script only ever adds a line, and validate_pull.py stops if any
line it accepted before was edited or removed.

This stops accidental self-approval. It does not stop deliberate tampering: anyone who can
edit files can write a log line by hand or change these scripts. See board-metrics/CLAUDE.md.
"""
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import preview_change as pc
import validate_pull as vp

HERE = Path(__file__).resolve().parent
LOG = HERE / "approvals" / "approvals.jsonl"


def refuse(msg):
    print(f"REFUSED  {msg}\n         Nothing was written to {LOG}.")
    sys.exit(1)


def confirm(eid):
    """Typed confirmation from a real terminal. No terminal, no approval."""
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        refuse("no terminal: approve.py only runs in your own terminal, with you typing the "
               "confirmation. It can't be piped, scripted or run by Claude.")
    try:
        tty_in = open("/dev/tty", "r")
        tty_out = open("/dev/tty", "w")
    except OSError as e:
        refuse(f"can't open /dev/tty ({e}): run this in your own terminal.")
    with tty_in, tty_out:
        tty_out.write(f"\nType {eid} to approve this change (anything else cancels): ")
        tty_out.flush()
        answer = tty_in.readline().strip()
    if answer != eid:
        refuse(f"confirmation was {answer!r}, not {eid!r}: cancelled.")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("pull")
    ap.add_argument("--event-id", required=True)
    ap.add_argument("--column", required=True)
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--reason", required=True)
    ap.add_argument("--accept-warnings", action="store_true")
    ap.add_argument("--dest", default=str(HERE / "pulled"))
    a = ap.parse_args(argv)

    # 1. A reason.
    if not a.reason.strip():
        refuse("--reason is blank: say why this is a real correction.")

    # 2. The cell really changed, from exactly --old to exactly --new.
    prev = Path(a.dest) / "events.csv"
    if not prev.exists():
        refuse(f"no accepted pull at {prev}: nothing to approve against.")
    try:
        p = pc.build(prev, a.pull)
    except ValueError as e:
        refuse(str(e))
    if a.column not in vp.HEADER or a.column == "event_id":
        refuse(f"--column {a.column!r} is not one of {vp.HEADER[1:]}.")
    match = [c for c in p["changes"] if c["event_id"] == a.event_id and c["column"] == a.column]
    if not match:
        refuse(f"{a.event_id} {a.column} did not change between the last accepted pull and PULL. "
               f"Changed cells: " + (", ".join(f"{c['event_id']} {c['column']}" for c in p["changes"]) or "none"))
    c = match[0]
    if a.old != c["old"]:
        refuse(f"--old {a.old!r} is wrong: the last accepted pull has {c['old']!r} for "
               f"{a.event_id} {a.column}.")
    if a.new != c["new"]:
        refuse(f"--new {a.new!r} is wrong: PULL has {c['new']!r} for {a.event_id} {a.column}.")

    # 3. Not already approved for this pull.
    entries = [json.loads(l) for l in LOG.read_text().splitlines() if l.strip()] if LOG.exists() else []
    key = (p["pull_sha256"], a.event_id, a.column, a.old, a.new)
    if any((e["pull_sha256"], e["event_id"], e["column"], e["old"], e["new"]) == key for e in entries):
        refuse(f"{a.event_id} {a.column} {a.old} -> {a.new} is already approved for this pull.")

    # 4. Preview, and warnings need an explicit --accept-warnings.
    print(pc.render(p))
    if p["warnings"] and not a.accept_warnings:
        refuse(f"the preview has {len(p['warnings'])} warning(s), listed above. Read them; to "
               f"approve anyway, run again with --accept-warnings.")

    who = subprocess.run(["git", "config", "user.name"], cwd=HERE, capture_output=True,
                         text=True).stdout.strip()
    if not who:
        refuse("git config user.name is empty: set it so the log records who approved.")
    print(f"\nApproving {a.event_id} {a.column}: {a.old} -> {a.new}\n  reason: {a.reason.strip()}\n"
          f"  by: {who}\n  pull sha256: {p['pull_sha256']}"
          + (f"\n  with {len(p['warnings'])} warning(s) accepted" if p["warnings"] else ""))

    # 5. A person at a real terminal.
    confirm(a.event_id)

    entry = {"seq": len(entries) + 1,
             "approved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "approved_by": who, "pull_file": Path(a.pull).name,  # name only, never the folder
             "pull_sha256": p["pull_sha256"],
             "event_id": a.event_id, "column": a.column, "old": a.old, "new": a.new,
             "reason": a.reason.strip(), "warnings_accepted": p["warnings"],
             "effect": {k: p[k] for k in ("changes", "disappeared", "metrics", "flags_created",
                                          "flags_cleared", "flags_reworded")}}
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as fh:  # append only, never rewrite
        fh.write(json.dumps(entry, default=str) + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    print(f"APPROVED  #{entry['seq']} appended to {LOG}. Pull again (or rerun validate_pull.py "
          f"on this pull) to accept it.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
