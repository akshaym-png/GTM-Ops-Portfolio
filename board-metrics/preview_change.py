"""Preview what a changed Sheet pull would do, before anyone approves it. Read-only.

    .venv/bin/python board-metrics/preview_change.py PULL [--dest DIR]   (default: board-metrics/pulled)

Compares PULL (a Sheet export that validate_pull.py stopped at gate 3) with DEST/events.csv,
the last accepted pull ("reported"). Works on temp copies; writes nothing to DEST or the Sheet.
Prints:
  - every changed cell (event_id, column, old -> new) and every row that disappeared
  - every month x metric (ARR bridge lines, NRR, GRR) that moves: reported -> new (change)
  - flags (sql/flags.sql) the change creates, clears, or rewords
  - for each changed customer, from the changed row on: does each row still add up?
      step:    previous row's mrr_after + mrr_change = mrr_after
      running: running total of mrr_change = mrr_after
    and a HALF-FIXED warning when only one of mrr_change / mrr_after changed on a row and the
    row no longer adds up.
All numbers come from sql/bridge.sql, sql/retention.sql and sql/flags.sql via flag_impact.py.
approve.py prints the same preview and stores it with each approval.
"""
import argparse
import hashlib
import shutil
import sys
import tempfile
from datetime import date
from pathlib import Path

import flag_impact as fi
import validate_pull as vp

HERE = Path(__file__).resolve().parent


def flags_for(path):
    """{(event_id, issue): note} from sql/flags.sql run on a temp copy of path."""
    tmp = tempfile.mkdtemp(prefix="preview_flags_")
    try:
        shutil.copyfile(path, Path(tmp) / "events.csv")
        return {(f["event_id"], f["issue"]): f["note"] for f in fi.run_sql("flags", tmp)}
    finally:
        shutil.rmtree(tmp)


def cell_changes(prev, now):
    """([{event_id, column, old, new}], [disappeared event_ids]) between two lists of row dicts."""
    p = {r["event_id"]: r for r in prev}
    n = {r["event_id"]: r for r in now}
    cells, gone = [], []
    for eid, old in p.items():
        if eid not in n:
            gone.append(eid)
            continue
        for k in vp.HEADER:
            if old[k] != n[eid][k]:
                cells.append({"event_id": eid, "column": k, "old": old[k], "new": n[eid][k]})
    return cells, gone


def consistency(rows, cid, from_id):
    """For customer cid, rows from from_id on: [{event_id, step_ok, running_ok, text}]."""
    out, prev_after, running, started = [], 0, 0, False
    for r in fi.customer_events(rows, cid):
        running += r["mrr_change"]
        started = started or r["event_id"] == from_id
        if started:
            step = prev_after + r["mrr_change"]
            out.append({
                "event_id": r["event_id"],
                "step_ok": step == r["mrr_after"],
                "running_ok": running == r["mrr_after"],
                "text": (f"{r['event_id']} {r['event_date']} {r['event_type']}: previous mrr_after "
                         f"{prev_after} + mrr_change {r['mrr_change']} = {step}, running total "
                         f"{running}, mrr_after {r['mrr_after']}")})
        prev_after = r["mrr_after"]
    return out


def build(prev_path, pull_path):
    """The preview as a dict. Raises ValueError if PULL fails the shape check (gate 2)."""
    problems, now, _ = vp.check_shape(vp.read(pull_path), date.today())
    if problems:
        raise ValueError("PULL fails the shape check:\n  " + "\n  ".join(problems))
    _p, prev, _ = vp.check_shape(vp.read(prev_path), date.today())
    cells, gone = cell_changes(prev, now)

    prev_rows, now_rows = fi.load_events(prev_path), fi.load_events(pull_path)
    rb, rr = fi.metrics(prev_rows)
    nb, nr = fi.metrics(now_rows)
    moves = []
    for reported, new, keys in ((rb, nb, fi.BRIDGE), (rr, nr, fi.RETENTION)):
        new_by = {r["month"]: r for r in new}
        for rep in reported:
            m = rep["month"]
            if m not in new_by:
                moves.append({"month": m, "metric": "(month)", "reported": "present",
                              "new": "missing", "change": ""})
                continue
            for k in keys:
                a, b = rep[k], new_by[m][k]
                if a != b:
                    ch = b - a if k in fi.BRIDGE else round(float(b) - float(a), 1)
                    moves.append({"month": m, "metric": k, "reported": a, "new": b, "change": ch})
        for m in new_by:
            if m not in {r["month"] for r in reported}:
                moves.append({"month": m, "metric": "(month)", "reported": "missing",
                              "new": "present", "change": ""})

    fp, fn = flags_for(prev_path), flags_for(pull_path)
    created = [{"event_id": e, "issue": i, "note": fn[(e, i)]} for (e, i) in sorted(fn) if (e, i) not in fp]
    cleared = [{"event_id": e, "issue": i, "note": fp[(e, i)]} for (e, i) in sorted(fp) if (e, i) not in fn]
    reworded = [{"event_id": e, "issue": i, "old": fp[(e, i)], "new": fn[(e, i)]}
                for (e, i) in sorted(fp) if (e, i) in fn and fp[(e, i)] != fn[(e, i)]]

    warnings, checks = [], []
    by_now = {r["event_id"]: r for r in now_rows}
    by_prev = {r["event_id"]: r for r in prev_rows}
    changed_ids = sorted({c["event_id"] for c in cells})
    for eid in changed_ids:
        cid = by_now[eid]["customer_id"]
        rows_now = consistency(now_rows, cid, eid)
        before = {c["event_id"]: c for c in consistency(prev_rows, by_prev[eid]["customer_id"], eid)}
        checks.append({"event_id": eid, "customer_id": cid, "rows": rows_now})
        cols = {c["column"] for c in cells if c["event_id"] == eid}
        this = next(c for c in rows_now if c["event_id"] == eid)
        if len(cols & {"mrr_change", "mrr_after"}) == 1 and not this["step_ok"]:
            only = (cols & {"mrr_change", "mrr_after"}).pop()
            other = "mrr_after" if only == "mrr_change" else "mrr_change"
            warnings.append(f"HALF-FIXED {eid}: only {only} changed and the row no longer adds up "
                            f"({this['text']}). {other} may need the same correction.")
        for c in rows_now:
            if c["step_ok"] and c["running_ok"]:
                continue
            was = before.get(c["event_id"])
            also = " (also off before this change)" if was and not (was["step_ok"] and was["running_ok"]) else ""
            what = []
            if not c["step_ok"]:
                what.append("step")
            if not c["running_ok"]:
                what.append("running total")
            warnings.append(f"DOES NOT ADD UP {cid} {c['event_id']} ({' and '.join(what)}){also}: {c['text']}")

    return {"pull": str(pull_path), "pull_sha256": hashlib.sha256(Path(pull_path).read_bytes()).hexdigest(),
            "reported": str(prev_path), "changes": cells, "disappeared": gone, "metrics": moves,
            "flags_created": created, "flags_cleared": cleared, "flags_reworded": reworded,
            "consistency": checks, "warnings": warnings}


def render(p):
    out = [f"candidate pull: {p['pull']}  sha256 {p['pull_sha256']}",
           f"reported (last accepted pull): {p['reported']}", "",
           f"== changed cells ({len(p['changes'])})"]
    out += [f"  {c['event_id']} {c['column']}: {c['old']} -> {c['new']}" for c in p["changes"]] or ["  none"]
    if p["disappeared"]:
        out += [f"  {e}: row disappeared" for e in p["disappeared"]]
    out += ["", f"== metrics that move ({len(p['metrics'])} month x metric)"]
    if p["metrics"]:
        out.append("  month,metric,reported,new,change")
        out += [f"  {m['month']},{m['metric']},{m['reported']},{m['new']},{m['change']}" for m in p["metrics"]]
    else:
        out.append("  no ARR, NRR or GRR figure moves in any month")
    out += ["", f"== flags created ({len(p['flags_created'])})"]
    out += [f"  {f['event_id']} {f['issue']}: {f['note']}" for f in p["flags_created"]] or ["  none"]
    out += [f"== flags cleared ({len(p['flags_cleared'])})"]
    out += [f"  {f['event_id']} {f['issue']}: {f['note']}" for f in p["flags_cleared"]] or ["  none"]
    if p["flags_reworded"]:
        out += [f"== flags reworded ({len(p['flags_reworded'])})"]
        out += [f"  {f['event_id']} {f['issue']}: {f['old']}  ->  {f['new']}" for f in p["flags_reworded"]]
    out += ["", "== later rows for each changed customer (from the changed row on)"]
    for c in p["consistency"]:
        out.append(f"  {c['customer_id']} (changed {c['event_id']}):")
        for r in c["rows"]:
            ok = "ok  " if r["step_ok"] and r["running_ok"] else "OFF "
            out.append(f"    {ok}{r['text']}")
    out += ["", f"== warnings ({len(p['warnings'])})"]
    out += [f"  WARNING {w}" for w in p["warnings"]] or ["  none"]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("pull")
    ap.add_argument("--dest", default=str(HERE / "pulled"))
    a = ap.parse_args(argv)
    prev = Path(a.dest) / "events.csv"
    if not prev.exists():
        print(f"no accepted pull at {prev}: nothing to compare with")
        return 1
    try:
        p = build(prev, a.pull)
    except ValueError as e:
        print(f"STOP  {e}")
        return 1
    print(render(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
