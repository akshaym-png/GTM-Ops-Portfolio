"""Referee for the board-metrics engine. Read-only: runs the SQL in sql/ fresh against
the billing log (it doesn't trust output/) and checks the results. Exit 1 on any FAIL.

    .venv/bin/python board-metrics/check.py                  # events.csv, strict
    .venv/bin/python board-metrics/check.py --source sheet   # pulled/events.csv

With --source sheet, (c) reports what flags.sql finds but doesn't require the planted issues:
a real billing export has no planted list. The default local run stays strict.
"""
import csv
import json
import os
import subprocess
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path
import duckdb

import source

HERE = Path(__file__).resolve().parent
EVENTS_DIR, _out, STRICT = source.resolve()
LOG = source.require_log(EVENTS_DIR)
os.chdir(EVENTS_DIR)  # the SQL reads events.csv relative to the working directory
print(f"billing log: {LOG}{'' if STRICT else '  (planted issues reported, not required)'}\n")
con = duckdb.connect()


def query(name):
    rel = con.sql((HERE / "sql" / f"{name}.sql").read_text())
    cols = rel.columns
    return [dict(zip(cols, row)) for row in rel.fetchall()]


bridge = query("bridge")
retention = query("retention")
flags = query("flags")
MOVES = ["new_arr", "reactivation_arr", "expansion_arr", "contraction_arr", "churn_arr"]
results = []


def report(label, failures, detail=""):
    ok = not failures
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {label}{(': ' + detail) if detail else ''}")
    for f in failures:
        print(f"        {f}")


# (a) Every month ties: start + movements = end, to the dollar.
bad = [f"{r['month']}: {r['start_arr']} + {sum(r[m] for m in MOVES)} != {r['end_arr']}"
       for r in bridge if r["start_arr"] + sum(r[m] for m in MOVES) != r["end_arr"]]
report("(a) bridge ties every month (start + movements = end)", bad, f"{len(bridge)} months")

# (b) Each month's end = next month's start.
bad = [f"{a['month']} end {a['end_arr']} != {b['month']} start {b['start_arr']}"
       for a, b in zip(bridge, bridge[1:]) if a["end_arr"] != b["start_arr"]]
report("(b) each month's end = next month's start", bad, f"{len(bridge) - 1} pairs")

# (c) flags.sql catches every planted issue. Expected IDs come from the generator itself
#     (`--show-planted` prints JSON and doesn't write events.csv), keyed by flags.sql issue name.
shown = subprocess.run([sys.executable, str(HERE / "generate_events.py"), "--show-planted"],
                       capture_output=True, text=True, check=True).stdout
EXPECTED = {issue: set(ids) for issue, ids in json.loads(shown).items()}
if len(EXPECTED) != 4:
    print(f"FAIL  generate_events.py --show-planted returned {len(EXPECTED)} issue types, expected 4")
    sys.exit(1)
flagged = defaultdict(set)
for f in flags:
    flagged[f["issue"]].add(f["event_id"])
bad = [f"{issue}: missing {sorted(ids - flagged[issue])}"
       for issue, ids in EXPECTED.items() if ids - flagged[issue]]
if STRICT:
    report("(c) flags.sql catches all 4 planted issues by event_id", bad,
           f"{sum(len(v) for v in EXPECTED.values())} planted events expected")
else:
    print(f"INFO  (c) flags.sql found {len(flags)} flagged events (not a pass/fail check on this source)")
    for issue in sorted(flagged):
        print(f"        {issue}: {sorted(flagged[issue])}")
    print(f"        planted issues not found here: {bad if bad else 'none'}")
extra = sorted((f["event_id"], f["issue"]) for f in flags
               if f["event_id"] not in EXPECTED.get(f["issue"], set()))
print(f"        flagged beyond the planted list: {extra if extra else 'none'}")

# (d) GRR never exceeds 100% (compared on unrounded dollars).
bad = [f"{r['month']}: capped {r['cohort_arr_now_capped']} > then {r['cohort_arr_then']}"
       for r in retention if r["cohort_arr_now_capped"] > r["cohort_arr_then"]]
report("(d) GRR never exceeds 100%", bad, f"{len(retention)} months")

# (e) End-of-month ARR recomputed in plain Python from events.csv matches the bridge.
#     Independent of the SQL, so a shared mistake in bridge.sql can't pass (a) and (b) alone.
events = defaultdict(list)
with open(LOG, newline="") as fh:
    for r in csv.DictReader(fh):
        events[r["customer_id"]].append((r["event_date"], r["event_id"], int(r["mrr_after"])))
bad = []
for r in bridge:
    y, m = map(int, r["month"].split("-"))
    month_end = (date(y + (m == 12), m % 12 + 1, 1)).toordinal() - 1
    cutoff = date.fromordinal(month_end).isoformat()
    mrr = 0
    for evs in events.values():
        upto = [e for e in evs if e[0] <= cutoff]
        mrr += max(upto)[2] if upto else 0
    if mrr * 12 != r["end_arr"]:
        bad.append(f"{r['month']}: python {mrr * 12} != bridge {r['end_arr']}")
report("(e) bridge end ARR matches an independent Python recompute", bad, f"{len(bridge)} months")

# (f) flag_impact.py's what-if engine: with no corrections it reproduces the reported bridge and
#     retention exactly, and running every scenario leaves events.csv byte-for-byte unchanged.
import hashlib  # noqa: E402
import flag_impact  # noqa: E402
before = hashlib.sha256(LOG.read_bytes()).hexdigest()
raw_rows = flag_impact.load_events(LOG)
same_bridge, same_ret = flag_impact.metrics(raw_rows)
bad = []
if same_bridge != bridge:
    bad.append("bridge from an unchanged copy of the log differs from the reported bridge")
if same_ret != retention:
    bad.append("retention from an unchanged copy of the log differs from the reported retention")
n_scen = 0
for _name, _issue, _cid, _ids, fixed in flag_impact.scenarios(raw_rows, EVENTS_DIR):
    flag_impact.metrics(fixed)
    n_scen += 1
if hashlib.sha256(LOG.read_bytes()).hexdigest() != before:
    bad.append("events.csv changed while running the what-if scenarios")
report("(f) what-if engine: identity reproduces reported figures, events.csv untouched", bad,
       f"{n_scen} scenarios run")

print(f"\n{sum(results)} of {len(results)} checks pass.")
sys.exit(0 if all(results) else 1)
