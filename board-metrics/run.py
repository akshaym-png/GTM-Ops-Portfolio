"""Run the board-metrics queries in sql/ against the billing log, print each result,
and write each to <output>/<name>.csv. Then runs flag_impact.py (what-if impact of each data
flag, written to <output>/flag_impact.csv). Works from any folder, e.g. from builder-portfolio/:

    .venv/bin/python board-metrics/run.py                  # events.csv -> output/
    .venv/bin/python board-metrics/run.py --source sheet   # pulled/events.csv -> output/sheet/
"""
import os
from pathlib import Path
import duckdb

import source

HERE = Path(__file__).resolve().parent
EVENTS_DIR, OUT, _strict = source.resolve()
source.require_log(EVENTS_DIR)
os.chdir(EVENTS_DIR)  # the SQL reads events.csv relative to the working directory
OUT.mkdir(parents=True, exist_ok=True)
SHOW = OUT.relative_to(HERE) if OUT.is_relative_to(HERE) else OUT
print(f"billing log: {(EVENTS_DIR / 'events.csv')}  ->  {SHOW}/\n")

QUERIES = ["flags", "bridge", "retention"]

con = duckdb.connect()
for name in QUERIES:
    rel = con.sql((HERE / "sql" / f"{name}.sql").read_text())
    print(f"== sql/{name}.sql  ->  {SHOW}/{name}.csv")
    rel.show(max_rows=1000, max_width=250)
    rel.write_csv(str(OUT / f"{name}.csv"))
    print()

import flag_impact  # noqa: E402  (same folder)
flag_impact.main(EVENTS_DIR, OUT)
