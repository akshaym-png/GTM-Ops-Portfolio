"""What-if impact of each data flag on the board metrics. Read-only on events.csv.

For each flag group (one issue on one customer, from sql/flags.sql run fresh), this builds a
corrected copy of the log in a temp folder, runs the same sql/bridge.sql and sql/retention.sql
against it, and compares every month's figures with the reported ones. A scenario "all" applies
every correction at once. events.csv is never written and the reported numbers never change.

Writes output/flag_impact.csv (long format, one row per scenario x month x metric):
    scenario, issue, customer_id, event_ids, month, base_month, metric, reported, if_corrected, change

    .venv/bin/python board-metrics/flag_impact.py

Each correction uses only values already in the log:
  duplicate            drop the flagged copy
  mrr_after_mismatch   set mrr_after to the running sum of mrr_change up to that event
  cancel_new_same_day  drop the cancel and recode the new as a downgrade from the pre-cancel MRR
  one_month_spike      set the spike event to the level the next flagged event lands on, and
                       make that next event a no-change event
"""
import csv
import os
import shutil
import tempfile
from collections import defaultdict
from pathlib import Path
import duckdb

HERE = Path(__file__).resolve().parent
FIELDS = ["event_id", "customer_id", "customer_name", "event_date", "event_type",
          "mrr_change", "mrr_after", "plan"]
BRIDGE = ["start_arr", "new_arr", "reactivation_arr", "expansion_arr",
          "contraction_arr", "churn_arr", "end_arr"]
RETENTION = ["nrr_pct", "grr_pct"]


def load_events(path=HERE / "events.csv"):
    with open(path, newline="") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["mrr_change"], r["mrr_after"] = int(r["mrr_change"]), int(r["mrr_after"])
    return rows


def run_sql(name, folder):
    """Run sql/<name>.sql with `folder` as the working directory (it reads events.csv there)."""
    old = os.getcwd()
    os.chdir(folder)
    try:
        rel = duckdb.connect().sql((HERE / "sql" / f"{name}.sql").read_text())
        return [dict(zip(rel.columns, row)) for row in rel.fetchall()]
    finally:
        os.chdir(old)


def metrics(rows):
    """Bridge and retention for a list of event rows, via a temp events.csv."""
    tmp = tempfile.mkdtemp(prefix="flag_impact_")
    try:
        with open(Path(tmp) / "events.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)
        return run_sql("bridge", tmp), run_sql("retention", tmp)
    finally:
        shutil.rmtree(tmp)


def flag_groups(folder=HERE):
    """{(issue, customer_id): [event_ids]} from sql/flags.sql, run fresh on folder/events.csv."""
    groups = defaultdict(list)
    for f in run_sql("flags", folder):
        groups[(f["issue"], f["customer_id"])].append(f["event_id"])
    return {k: sorted(v) for k, v in sorted(groups.items())}


def customer_events(rows, cid):
    return sorted((r for r in rows if r["customer_id"] == cid),
                  key=lambda r: (r["event_date"], r["event_id"]))


def correct(rows, issue, cid, ids):
    """Return a corrected copy of rows for one flag group. Never touches the input."""
    rows = [dict(r) for r in rows]
    by_id = {r["event_id"]: r for r in rows}
    if issue == "duplicate":
        return [r for r in rows if r["event_id"] not in ids]
    if issue == "mrr_after_mismatch":
        running = 0
        for r in customer_events(rows, cid):
            running += r["mrr_change"]
            if r["event_id"] in ids:
                r["mrr_after"] = running
        return rows
    if issue == "cancel_new_same_day":
        cancel = next(by_id[i] for i in ids if by_id[i]["event_type"] == "cancel")
        new = next(by_id[i] for i in ids if by_id[i]["event_type"] == "new")
        before = cancel["mrr_after"] - cancel["mrr_change"]
        new["event_type"] = "downgrade" if new["mrr_after"] < before else "upgrade"
        new["mrr_change"] = new["mrr_after"] - before
        return [r for r in rows if r is not cancel]
    if issue == "one_month_spike":
        spike, back = sorted((by_id[i] for i in ids), key=lambda r: (r["event_date"], r["event_id"]))
        spike["mrr_change"] += back["mrr_after"] - spike["mrr_after"]
        spike["mrr_after"] = back["mrr_after"]
        back["mrr_change"] = 0
        return rows
    raise ValueError(f"no correction defined for issue {issue!r}")


def scenarios(rows=None, folder=HERE):
    """[(scenario, issue, customer_id, event_ids, corrected_rows)], one per group plus 'all'."""
    rows = load_events(folder / "events.csv") if rows is None else rows
    groups = flag_groups(folder)
    out = []
    combined = rows
    # Duplicates first, so the other corrections see a deduped log in 'all'.
    for (issue, cid), ids in sorted(groups.items(), key=lambda kv: kv[0][0] != "duplicate"):
        out.append((f"{issue}:{cid}", issue, cid, ids, correct(rows, issue, cid, ids)))
        combined = correct(combined, issue, cid, ids)
    all_ids = sorted(i for ids in groups.values() for i in ids)
    out.append(("all", "all", "", all_ids, combined))
    return out


def main(folder=HERE, out_dir=HERE / "output"):
    rows = load_events(folder / "events.csv")
    rep_bridge, rep_ret = metrics(rows)
    rep_b = {r["month"]: r for r in rep_bridge}
    rep_r = {r["month"]: r for r in rep_ret}
    out = []
    for name, issue, cid, ids, fixed in scenarios(rows, folder):
        cor_bridge, cor_ret = metrics(fixed)
        cor_b = {r["month"]: r for r in cor_bridge}
        cor_r = {r["month"]: r for r in cor_ret}
        base = dict(scenario=name, issue=issue, customer_id=cid, event_ids=" ".join(ids))
        for m, rep in rep_b.items():
            for k in BRIDGE:
                out.append({**base, "month": m, "base_month": "", "metric": k,
                            "reported": rep[k], "if_corrected": cor_b[m][k],
                            "change": cor_b[m][k] - rep[k]})
        for m, rep in rep_r.items():
            for k in RETENTION:
                out.append({**base, "month": m, "base_month": rep["base_month"], "metric": k,
                            "reported": rep[k], "if_corrected": cor_r[m][k],
                            "change": round(float(cor_r[m][k]) - float(rep[k]), 1)})
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "flag_impact.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    nonzero = [r for r in out if r["change"] != 0]
    show = out_dir.relative_to(HERE) if out_dir.is_relative_to(HERE) else out_dir
    print(f"== flag_impact.py  ->  {show}/flag_impact.csv: {len(out)} rows, "
          f"{len(nonzero)} with a non-zero change")
    print("scenario,month,base_month,metric,reported,if_corrected,change")
    for r in nonzero:
        print(f"{r['scenario']},{r['month']},{r['base_month']},{r['metric']},"
              f"{r['reported']},{r['if_corrected']},{r['change']}")


if __name__ == "__main__":
    main()
