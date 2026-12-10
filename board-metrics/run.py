"""Run the board-metrics queries in sql/ against events.csv, print each result,
and write each to output/<name>.csv. Works from any folder, e.g. from builder-portfolio/:

    .venv/bin/python board-metrics/run.py
"""
import os
from pathlib import Path
import duckdb

HERE = Path(__file__).resolve().parent
os.chdir(HERE)  # the SQL reads events.csv relative to this folder
OUT = HERE / "output"
OUT.mkdir(exist_ok=True)

QUERIES = ["flags", "bridge", "retention"]

con = duckdb.connect()
for name in QUERIES:
    rel = con.sql((HERE / "sql" / f"{name}.sql").read_text())
    print(f"== sql/{name}.sql  ->  output/{name}.csv")
    rel.show(max_rows=1000, max_width=250)
    rel.write_csv(str(OUT / f"{name}.csv"))
    print()
