"""Run every BizOps query and check in sql/ against the cleaned CRM in crm/.
Works from any folder, e.g. from builder-portfolio/:

    .venv/bin/python crm-cleanup-loop/run.py
"""
import os
from pathlib import Path
import duckdb

HERE = Path(__file__).resolve().parent
os.chdir(HERE)  # SQL files read crm/*.csv relative to this folder
SQL = HERE / "sql"
con = duckdb.connect()
for f in sorted(SQL.glob("q*.sql")) + sorted((SQL / "checks").glob("*.sql")):
    print(f"== {f.relative_to(HERE)}")
    con.sql(f.read_text()).show(max_rows=1000, max_width=200)
    print()
