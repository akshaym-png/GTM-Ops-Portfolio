"""Show that crm.duckdb rejects bad data a spreadsheet would accept.

    .venv/bin/python crm-cleanup-loop/prove_db.py      (from builder-portfolio/, after build_db.py)

Tries 3 bad inserts against the database (each must fail), then appends the same
3 rows to a temporary copy of the CSVs (each is accepted), then deletes the copy.
The real crm/*.csv files and crm.duckdb are left unchanged.
"""
import csv
import shutil
import tempfile
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
con = duckdb.connect(str(HERE / "crm.duckdb"))

BAD = [
    ("Duplicate account_id A007", "accounts",
     ["A007", "Lumenrail Copy", "lumenrail-copy.io", "Healthtech", "NA-East", "60", "Priya Shah"]),
    ("Deal pointing at account A999", "deals",
     ["D999", "A999", "Ghost Co - New Biz", "Demo", "48000", "2026-12-31", "Priya Shah"]),
    ("Deal with amount 'forty-eight thousand'", "deals",
     ["D998", "A007", "Lumenrail - New Biz", "Demo", "forty-eight thousand", "2026-12-31", "Priya Shah"]),
]

before = {t: con.execute(f"SELECT count(*) FROM {t}").fetchall()[0][0] for t in ("accounts", "deals")}
failures = 0
print("=== Database (crm.duckdb)")
for label, table, row in BAD:
    print(f"\n-- {label}")
    try:
        con.execute(f"INSERT INTO {table} VALUES ({', '.join('?' * len(row))})", row)
        print("ACCEPTED  <-- should have been rejected")
        failures += 1
    except duckdb.Error as e:
        print(f"REJECTED  {type(e).__name__}: {e}")
after = {t: con.execute(f"SELECT count(*) FROM {t}").fetchall()[0][0] for t in ("accounts", "deals")}
print(f"\nRow counts before {before}, after {after}")
con.close()

print("\n=== Spreadsheet (temp copy of the CSVs)")
tmp = Path(tempfile.mkdtemp(prefix="crm_csv_copy_"))
try:
    for name in ("accounts.csv", "deals.csv"):
        shutil.copy(HERE / "crm" / name, tmp / name)
    for label, table, row in BAD:
        with open(tmp / f"{table}.csv", "a", newline="") as fh:
            csv.writer(fh).writerow(row)
        print(f"ACCEPTED  {label}: appended {row}")
    for name in ("accounts.csv", "deals.csv"):
        with open(tmp / name, newline="") as fh:
            rows = list(csv.DictReader(fh))
        print(f"  {name}: {len(rows)} rows, read back with no error")
    dup = [r for r in csv.DictReader(open(tmp / "accounts.csv")) if r["account_id"] == "A007"]
    print(f"  accounts.csv now has {len(dup)} rows with account_id A007")
finally:
    shutil.rmtree(tmp)
print(f"Temp copy deleted: {not tmp.exists()}")

raise SystemExit(1 if failures else 0)
