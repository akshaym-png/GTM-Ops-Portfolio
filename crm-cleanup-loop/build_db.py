"""Load the cleaned CRM CSVs into a DuckDB database with real constraints.

    .venv/bin/python crm-cleanup-loop/build_db.py      (from builder-portfolio/)

Rebuilds crm.duckdb from scratch every run. Reads crm/*.csv and never edits them.
Rows whose account_id doesn't exist in accounts can't pass the foreign key, so they
go to deals_needs_review / contacts_needs_review with a reason. No placeholder
accounts are ever created.
"""
import os
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
DB = HERE / "crm.duckdb"
os.chdir(HERE)

if DB.exists():
    DB.unlink()
con = duckdb.connect(str(DB))

con.execute("""
CREATE TABLE accounts (
    account_id VARCHAR PRIMARY KEY,
    name       VARCHAR NOT NULL,
    domain     VARCHAR NOT NULL,
    industry   VARCHAR,
    region     VARCHAR,
    employees  BIGINT,
    owner      VARCHAR
);
CREATE TABLE contacts (
    contact_id VARCHAR PRIMARY KEY,
    account_id VARCHAR NOT NULL REFERENCES accounts (account_id),
    first_name VARCHAR,
    last_name  VARCHAR,
    title      VARCHAR,
    email      VARCHAR
);
CREATE TABLE deals (
    deal_id    VARCHAR PRIMARY KEY,
    account_id VARCHAR NOT NULL REFERENCES accounts (account_id),
    name       VARCHAR,
    stage      VARCHAR NOT NULL CHECK (stage IN
               ('Discovery', 'Demo', 'Proposal', 'Negotiation', 'Closed Won', 'Closed Lost')),
    amount     BIGINT,   -- nullable: 3 Closed Won deals have no amount (in needs_review.csv)
    close_date DATE,
    owner      VARCHAR
);
-- Same columns as the main tables, no constraints, plus why the row is here.
CREATE TABLE contacts_needs_review AS SELECT *, ''::VARCHAR AS reason FROM contacts LIMIT 0;
CREATE TABLE deals_needs_review    AS SELECT *, ''::VARCHAR AS reason FROM deals    LIMIT 0;
""")

# Column types are spelled out so the load never depends on CSV type guessing.
ACCOUNT_COLS = "{'account_id':'VARCHAR','name':'VARCHAR','domain':'VARCHAR','industry':'VARCHAR'," \
               "'region':'VARCHAR','employees':'BIGINT','owner':'VARCHAR'}"
CONTACT_COLS = "{'contact_id':'VARCHAR','account_id':'VARCHAR','first_name':'VARCHAR'," \
               "'last_name':'VARCHAR','title':'VARCHAR','email':'VARCHAR'}"
DEAL_COLS = "{'deal_id':'VARCHAR','account_id':'VARCHAR','name':'VARCHAR','stage':'VARCHAR'," \
            "'amount':'BIGINT','close_date':'DATE','owner':'VARCHAR'}"

con.execute(f"INSERT INTO accounts SELECT * FROM read_csv('crm/accounts.csv', header=true, columns={ACCOUNT_COLS})")

for table, cols in (("contacts", CONTACT_COLS), ("deals", DEAL_COLS)):
    src = f"read_csv('crm/{table}.csv', header=true, columns={cols})"
    # Rows that would fail the foreign key go to review, not the main table.
    con.execute(f"""
        INSERT INTO {table}_needs_review
        SELECT s.*, 'account_id ' || s.account_id || ' not in accounts' AS reason
        FROM {src} s ANTI JOIN accounts a ON s.account_id = a.account_id
    """)
    con.execute(f"INSERT INTO {table} SELECT s.* FROM {src} s SEMI JOIN accounts a ON s.account_id = a.account_id")

print("Loaded crm.duckdb:")
for t in ["accounts", "contacts", "deals", "contacts_needs_review", "deals_needs_review"]:
    print(f"  {t:<22} {con.execute(f'SELECT count(*) FROM {t}').fetchall()[0][0]} rows")
con.sql("SELECT deal_id, account_id, name, stage, amount, reason FROM deals_needs_review ORDER BY deal_id").show()
con.close()
