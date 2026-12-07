"""The referee's evidence. Reads crm/ and reports/, prints PASS/FAIL per rule.

    python3 check.py

Exit code 0 = every check passes. Exit code 1 = at least one fails.
It only reads files. It never changes anything.
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent
REGION_OWNER = {"NA-East": "Priya Shah", "NA-West": "Marcus Lee", "EMEA": "Sofia Romero"}
OPEN_STAGES = ["Discovery", "Demo", "Proposal", "Negotiation"]
VALID_STAGES = set(OPEN_STAGES + ["Closed Won", "Closed Lost"])
REVIEWABLE = {"missing_amount", "orphan_account", "invalid_email", "account_mismatch"}
EMAIL_RE = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$")
EXPECTED = {"accounts": 50, "contacts": 80, "deals": 60}


def load(name, folder="crm"):
    with open(ROOT / folder / name, newline="") as fh:
        return list(csv.DictReader(fh))


accounts = load("accounts.csv")
contacts = load("contacts.csv")
deals = load("deals.csv")
review = load("needs_review.csv")
report = load("pipeline_summary.csv", "reports")

account_ids = {a["account_id"] for a in accounts}
in_review = {(r["record_id"], r["issue"]) for r in review}
results = []


def check(name, problems):
    results.append((name, problems))


# 1. no duplicate accounts by domain
seen, dupes = {}, []
for a in accounts:
    d = a["domain"].strip().lower()
    if d in seen:
        dupes.append(f"{a['account_id']} duplicates {seen[d]} ({d})")
    else:
        seen[d] = a["account_id"]
check("No duplicate accounts (by domain)", dupes)

# 2. every account has the right owner for its region
check("Every account owned by its region's rep", [
    f"{a['account_id']} {a['name']}: owner '{a['owner']}', should be '{REGION_OWNER.get(a['region'], '?')}'"
    for a in accounts if a["owner"] != REGION_OWNER.get(a["region"])])

# 3. every deal stage is a real stage
check("Every deal stage is valid", [
    f"{d['deal_id']}: '{d['stage']}'" for d in deals if d["stage"] not in VALID_STAGES])

# 4. every email is valid, or sent to review
check("Every email valid (or in needs_review)", [
    f"{c['contact_id']}: '{c['email']}'" for c in contacts
    if not EMAIL_RE.match(c["email"]) and (c["contact_id"], "invalid_email") not in in_review])

# 5. every Closed Won deal has an amount, or sent to review
check("Every Closed Won deal has an amount (or in needs_review)", [
    f"{d['deal_id']}" for d in deals
    if d["stage"] == "Closed Won" and not d["amount"].strip()
    and (d["deal_id"], "missing_amount") not in in_review])

# 6. every deal/contact points at a real account, or sent to review
orphans = [f"deal {d['deal_id']} -> {d['account_id']}" for d in deals
           if d["account_id"] not in account_ids and (d["deal_id"], "orphan_account") not in in_review]
orphans += [f"contact {c['contact_id']} -> {c['account_id']}" for c in contacts
            if c["account_id"] not in account_ids and (c["contact_id"], "orphan_account") not in in_review]
check("Every deal and contact points at a real account (or in needs_review)", orphans)

# 7. pipeline report matches the deals, to the dollar
actual = {s: [0, 0] for s in OPEN_STAGES}
for d in deals:
    if d["stage"] in actual:
        actual[d["stage"]][0] += 1
        actual[d["stage"]][1] += int(float(d["amount"] or 0))
rep = {r["stage"]: (int(r["deal_count"]), int(float(r["total_amount"]))) for r in report}
check("Pipeline report matches deals.csv", [
    f"{s}: report says {rep.get(s)}, deals say {tuple(actual[s])}"
    for s in OPEN_STAGES if rep.get(s) != tuple(actual[s])])

# 8. nothing deleted to make problems disappear
counts = {"accounts": len(accounts), "contacts": len(contacts), "deals": len(deals)}
check("No records lost (50 accounts after merge, 80 contacts, 60 deals)", [
    f"{k}: {counts[k]}, expected {v}" for k, v in EXPECTED.items() if counts[k] != v])

# 9. review queue is honest: only issues the rules can't fix, on records that exist
all_ids = account_ids | {c["contact_id"] for c in contacts} | {d["deal_id"] for d in deals}
check("needs_review only holds unfixable issues on real records", [
    f"{r['record_id']}: '{r['issue']}'" for r in review
    if r["issue"] not in REVIEWABLE or r["record_id"] not in all_ids])

# 10. every deal's name starts with its account's name, or sent to review
acct_name = {a["account_id"]: a["name"] for a in accounts}
check("Every deal name matches its account (or in needs_review)", [
    f"{d['deal_id']} '{d['name']}' on {d['account_id']} '{acct_name[d['account_id']]}'"
    for d in deals
    if d["account_id"] in acct_name
    and not d["name"].lower().startswith(acct_name[d["account_id"]].lower())
    and (d["deal_id"], "account_mismatch") not in in_review])

# ---- print ----
passed = 0
for name, problems in results:
    if problems:
        print(f"FAIL  {name}  ({len(problems)})")
        for p in problems[:8]:
            print(f"        - {p}")
        if len(problems) > 8:
            print(f"        ... and {len(problems) - 8} more")
    else:
        passed += 1
        print(f"PASS  {name}")
print(f"\n{passed} of {len(results)} checks pass. needs_review rows: {len(review)}")
sys.exit(0 if passed == len(results) else 1)
