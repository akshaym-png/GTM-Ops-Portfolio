"""Gate between a Google Sheet export and the metrics. Stdlib only. Never edits a value.

    python3 board-metrics/validate_pull.py PULL_A PULL_B --file-id ID --rev-before R --rev-after R
                                           [--dest DIR]   (default: board-metrics/pulled)

PULL_A and PULL_B are two exports of the same Sheet, taken one after the other. It accepts the
pull only if every gate passes, in this order:
  1. same pull twice: sha256(PULL_A) == sha256(PULL_B), and the Drive revision id was the same
     before and after (the connector can't download a pinned revision, so this stands in for it)
  2. shape and values: exact header, ids, dates, types (each problem named by its Sheet cell)
  3. history: every row accepted last time is still there and unchanged. A changed or missing
     row stops the run and prints old -> new. New rows are fine and get listed.
     Exception: a changed cell passes if approvals/approvals.jsonl has an entry for this exact
     pull (sha256) with the same event_id, column, old and new value. Entries are written by
     approve.py, which only the owner runs. Any change without one still stops. A row that
     disappeared always stops. Before that, the log is checked: every line it held at the last
     accepted pull must still be there, byte for byte (manifest.json records count + sha256).
Then it copies PULL_A byte for byte to DEST/events.csv and writes DEST/manifest.json.
Exit codes: 0 accepted, 1 bad pull (gate 1 or 2) or approvals log edited, 2 past rows changed
without an approval (gate 3).
"""
import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
from datetime import date, datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
APPROVALS = HERE / "approvals" / "approvals.jsonl"  # fixed path, no flag to point elsewhere
HEADER = ["event_id", "customer_id", "customer_name", "event_date", "event_type",
          "mrr_change", "mrr_after", "plan"]
EVENT_TYPES = {"new", "upgrade", "downgrade", "cancel", "reactivate"}
INT = re.compile(r"-?\d+")


def col(i):
    """0-based column index -> Sheet letter (A..Z, AA..)."""
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.reader(fh))


def check_shape(rows, today):
    """Return (problems, data_rows as dicts, blank_trailing_rows)."""
    problems = []
    if not rows:
        return ["file is empty"], [], 0
    header = rows[0]
    if header != HEADER:
        for i in range(max(len(header), len(HEADER))):
            got = header[i] if i < len(header) else "(missing)"
            want = HEADER[i] if i < len(HEADER) else "(no column expected)"
            if got != want:
                problems.append(f"{col(i)}1: header is {got!r}, expected {want!r}")
        return problems, [], 0  # values can't be checked against a wrong header
    body = rows[1:]
    blank = 0
    while body and all(c.strip() == "" for c in body[-1]):
        body.pop()
        blank += 1
    seen = {}
    data = []
    for n, row in enumerate(body, start=2):  # Sheet row number
        if len(row) != len(HEADER):
            problems.append(f"row {n}: {len(row)} cells, expected {len(HEADER)}")
            continue
        r = dict(zip(HEADER, row))
        cell = {k: f"{col(i)}{n}" for i, k in enumerate(HEADER)}
        for k in HEADER:
            if r[k].strip() == "":
                problems.append(f"{cell[k]}: {k} is blank")
            elif r[k] != r[k].strip():
                problems.append(f"{cell[k]}: {k} {r[k]!r} has leading/trailing spaces")
        if r["event_id"] and not re.fullmatch(r"E\d{5}", r["event_id"]):
            problems.append(f"{cell['event_id']}: event_id {r['event_id']!r} is not E + 5 digits")
        if r["event_id"] in seen:
            problems.append(f"{cell['event_id']}: event_id {r['event_id']} repeats row {seen[r['event_id']]}")
        seen.setdefault(r["event_id"], n)
        if r["customer_id"] and not re.fullmatch(r"C\d{3}", r["customer_id"]):
            problems.append(f"{cell['customer_id']}: customer_id {r['customer_id']!r} is not C + 3 digits")
        d = r["event_date"]
        if d:
            try:
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
                    raise ValueError
                parsed = date.fromisoformat(d)
                if parsed > today:
                    problems.append(f"{cell['event_date']}: event_date {d} is in the future")
            except ValueError:
                problems.append(f"{cell['event_date']}: event_date {d!r} is not a real YYYY-MM-DD date")
        if r["event_type"] and r["event_type"] not in EVENT_TYPES:
            problems.append(f"{cell['event_type']}: event_type {r['event_type']!r} not in {sorted(EVENT_TYPES)}")
        for k in ("mrr_change", "mrr_after"):
            if r[k] and not INT.fullmatch(r[k]):
                problems.append(f"{cell[k]}: {k} {r[k]!r} is not a plain whole number")
        data.append(r)
    return problems, data, blank


def history(prev_rows, new_rows):
    """Rows from the last accepted pull that changed or disappeared, and event_ids added.
    Each change is (text, key); key is (event_id, column, old, new), or None for a lost row."""
    prev = {r["event_id"]: r for r in prev_rows}
    now = {r["event_id"]: r for r in new_rows}
    changes = []
    for eid, old in prev.items():
        if eid not in now:
            changes.append((f"{eid}: row disappeared (was {','.join(old[k] for k in HEADER)})", None))
            continue
        for k in HEADER:
            if old[k] != now[eid][k]:
                changes.append((f"{eid} {k}: {old[k]} -> {now[eid][k]}", (eid, k, old[k], now[eid][k])))
    added = [eid for eid in now if eid not in prev]
    return changes, added


def approvals_log():
    """(raw lines as bytes, parsed entries). Missing log = empty."""
    if not APPROVALS.exists():
        return [], []
    lines = APPROVALS.read_bytes().splitlines(keepends=True)
    return lines, [json.loads(l) for l in lines if l.strip()]


def log_intact(dest, lines):
    """Problem text if lines the log held at the last accepted pull were edited or removed."""
    mf = dest / "manifest.json"
    if not mf.exists():
        return None
    m = json.loads(mf.read_text())
    n, want = m.get("approvals_lines"), m.get("approvals_sha256")
    if n is None:
        return None  # manifest from before approvals existed
    if len(lines) < n:
        return f"it had {n} line(s) at the last accepted pull, now {len(lines)}: entries were removed"
    if hashlib.sha256(b"".join(lines[:n])).hexdigest() != want:
        return f"its first {n} line(s) differ from the last accepted pull: an old entry was edited"
    return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("pull_a")
    ap.add_argument("pull_b")
    ap.add_argument("--file-id", required=True)
    ap.add_argument("--rev-before", required=True)
    ap.add_argument("--rev-after", required=True)
    ap.add_argument("--dest", default=str(HERE / "pulled"))
    ap.add_argument("--today", default=date.today().isoformat(), help="for tests only")
    a = ap.parse_args(argv)
    dest = Path(a.dest)

    # Gate 1: the same pull twice.
    ha, hb = sha(a.pull_a), sha(a.pull_b)
    print(f"pull A sha256 {ha}\npull B sha256 {hb}")
    print(f"revision before {a.rev_before}, after {a.rev_after}")
    if ha != hb:
        print("STOP  gate 1: the two pulls differ. The Sheet changed between pulls; pull again.")
        return 1
    if a.rev_before != a.rev_after:
        print("STOP  gate 1: the Drive revision changed during the pull; pull again.")
        return 1
    print("PASS  gate 1: both pulls identical, revision unchanged")

    # Gate 2: shape and values.
    problems, data, blank = check_shape(read(a.pull_a), date.fromisoformat(a.today))
    if problems:
        print(f"STOP  gate 2: {len(problems)} problem(s) in the Sheet. Nothing was changed; "
              f"fix them in the Sheet or tell me which are intended:")
        for p in problems:
            print(f"        {p}")
        return 1
    print(f"PASS  gate 2: header and {len(data)} rows valid"
          + (f" ({blank} empty trailing rows ignored)" if blank else ""))

    # Gate 3: past rows unchanged since the last accepted pull.
    last = dest / "events.csv"
    lines, entries = approvals_log()
    problem = log_intact(dest, lines)
    if problem:
        print(f"STOP  gate 3: the approvals log {APPROVALS} was changed: {problem}. It is "
              f"append-only. Nothing was written.")
        return 1
    used = []
    if last.exists():
        _p, prev, _b = check_shape(read(last), date.fromisoformat(a.today))
        changes, added = history(prev, data)
        approved = {(e["event_id"], e["column"], e["old"], e["new"]): e
                    for e in entries if e.get("pull_sha256") == ha}
        ok = [(t, approved[k]) for t, k in changes if k in approved]
        not_ok = [t for t, k in changes if k not in approved]
        if not_ok:
            print(f"STOP  gate 3: {len(not_ok)} past value(s) changed or disappeared since the "
                  f"last accepted pull ({sha(last)[:12]}) without an approval. Old -> new:")
            for t in not_ok:
                print(f"        {t}")
            for t, e in ok:
                print(f"        (approved #{e['seq']} by {e['approved_by']}: {t})")
            print("        The last accepted pull is kept; nothing was written.\n"
                  "        Review: preview_change.py on this pull. Approving is the owner's: "
                  "approve.py, in their own terminal.")
            return 2
        used = [e["seq"] for _t, e in ok]
        for t, e in ok:
            print(f"APPROVED  {t}  (#{e['seq']} by {e['approved_by']} at {e['approved_at']}: {e['reason']})")
        print(f"PASS  gate 3: {len(prev)} previously accepted rows unchanged"
              + (f" apart from {len(ok)} approved value(s)" if ok else "")
              + f"; {len(added)} new row(s){': ' + ', '.join(added) if added else ''}")
    else:
        added = [r["event_id"] for r in data]
        print(f"PASS  gate 3: first pull, no history to compare ({len(data)} rows become the baseline)")

    dest.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(a.pull_a, last)
    manifest = {"file_id": a.file_id, "revision_id": a.rev_after,
                "pulled_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "sha256": ha, "rows": len(data), "new_rows": len(added),
                "approvals_used": used, "approvals_lines": len(lines),
                "approvals_sha256": hashlib.sha256(b"".join(lines)).hexdigest()}
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"ACCEPTED  {last} ({len(data)} rows) and manifest.json written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
