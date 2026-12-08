"""Checks on crm.duckdb: nothing lost between the CSVs and the database.

    .venv/bin/python crm-cleanup-loop/check_db.py      (from builder-portfolio/, after build_db.py)

Exit 0 if every check passes, 1 otherwise. Read-only.
"""
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
con = duckdb.connect(str(HERE / "crm.duckdb"), read_only=True)


def one(sql):
    return con.execute(sql).fetchall()[0][0]


OPEN = "stage NOT IN ('Closed Won', 'Closed Lost')"
checks = [
    ("accounts = 50", one("SELECT count(*) FROM accounts"), 50),
    ("contacts + contacts_needs_review = 80",
     one("SELECT (SELECT count(*) FROM contacts) + (SELECT count(*) FROM contacts_needs_review)"), 80),
    ("deals + deals_needs_review = 60",
     one("SELECT (SELECT count(*) FROM deals) + (SELECT count(*) FROM deals_needs_review)"), 60),
    ("open pipeline in deals + deals_needs_review = 1,818,000",
     one(f"SELECT (SELECT coalesce(sum(amount), 0) FROM deals WHERE {OPEN})"
         f"     + (SELECT coalesce(sum(amount), 0) FROM deals_needs_review WHERE {OPEN})"), 1_818_000),
]

passed = 0
for name, got, want in checks:
    ok = got == want
    passed += ok
    print(f"{'PASS' if ok else 'FAIL'}  {name}  (got {got:,})")

con.sql("SELECT 'deals' AS tbl, count(*) AS rows, sum(amount) FILTER (WHERE " + OPEN + ") AS open_amount FROM deals "
        "UNION ALL SELECT 'deals_needs_review', count(*), sum(amount) FILTER (WHERE " + OPEN + ") FROM deals_needs_review").show()

print("contacts_needs_review:")
con.sql("SELECT * FROM contacts_needs_review ORDER BY contact_id").show(max_width=200)
print("deals_needs_review:")
con.sql("SELECT * FROM deals_needs_review ORDER BY deal_id").show(max_width=200)

print(f"{passed} of {len(checks)} checks pass.")
raise SystemExit(0 if passed == len(checks) else 1)
