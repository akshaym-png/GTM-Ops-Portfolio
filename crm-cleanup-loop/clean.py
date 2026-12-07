"""Clean the fake CRM in crm/ according to RULES.md. Repeatable: running it on
already-clean data changes nothing and rebuilds the same review queue and report.

    python3 clean.py

Order: normalize -> dedupe/merge accounts -> set owners -> validate -> rebuild report.
Never deletes deals or contacts. Never invents amounts, accounts or emails.
"""
import csv
import difflib
import re
from pathlib import Path

ROOT = Path(__file__).parent
CRM = ROOT / "crm"
REPORTS = ROOT / "reports"

REGION_OWNER = {"NA-East": "Priya Shah", "NA-West": "Marcus Lee", "EMEA": "Sofia Romero"}
OPEN_STAGES = ["Discovery", "Demo", "Proposal", "Negotiation"]
VALID_STAGES = OPEN_STAGES + ["Closed Won", "Closed Lost"]
STAGE_ALIASES = {"prospecting": "Discovery"}  # not a stage here; RULES.md maps it to Discovery
EMAIL_RE = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$")

# Free-text fields where an all-lowercase or ALL-CAPS value gets title-cased.
# Mixed-case values are left alone so names like "Kestrel AI" or "HR Tech" survive.
TEXT_FIELDS = {
    "accounts": ["name", "industry"],
    "contacts": ["first_name", "last_name", "title"],
    "deals": ["name"],
}


def load(path):
    with open(path, newline="") as fh:
        reader = csv.DictReader(fh)
        return reader.fieldnames, list(reader)


def save(path, fields, rows):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def fix_case(value):
    letters = [c for c in value if c.isalpha()]
    if letters and (value.islower() or (value.isupper() and len(letters) > 3)):
        return value.title()
    return value


def canon(value, options):
    """Match value to one of options ignoring case; return None if no match."""
    for o in options:
        if value.lower() == o.lower():
            return o
    return None


def fix_stage(stage):
    s = " ".join(stage.split())
    if not s:
        return s
    if s.lower() in STAGE_ALIASES:
        return STAGE_ALIASES[s.lower()]
    exact = canon(s, VALID_STAGES)
    if exact:
        return exact
    # obvious typos only: a close spelling match (e.g. "Negotiaton")
    close = difflib.get_close_matches(s.lower(), [v.lower() for v in VALID_STAGES], n=1, cutoff=0.85)
    return canon(close[0], VALID_STAGES) if close else s


def fix_email(email):
    e = "".join(email.split()).lower()
    e = re.sub(r"@{2,}", "@", e)
    return e


# ---------------------------------------------------------------- load
acc_fields, accounts = load(CRM / "accounts.csv")
con_fields, contacts = load(CRM / "contacts.csv")
deal_fields, deals = load(CRM / "deals.csv")
before = {"accounts": len(accounts), "contacts": len(contacts), "deals": len(deals)}

# ---------------------------------------------------------------- 1. normalize
for table, rows in (("accounts", accounts), ("contacts", contacts), ("deals", deals)):
    for r in rows:
        for k, v in r.items():
            r[k] = " ".join((v or "").split())  # trim + collapse inner whitespace
        for k in TEXT_FIELDS[table]:
            r[k] = fix_case(r[k])

for a in accounts:
    a["account_id"] = a["account_id"].upper()
    a["domain"] = a["domain"].lower()
    a["region"] = canon(a["region"], REGION_OWNER) or a["region"]
    a["owner"] = canon(a["owner"], REGION_OWNER.values()) or a["owner"]

for c in contacts:
    c["contact_id"] = c["contact_id"].upper()
    c["account_id"] = c["account_id"].upper()
    c["email"] = fix_email(c["email"])

for d in deals:
    d["deal_id"] = d["deal_id"].upper()
    d["account_id"] = d["account_id"].upper()
    d["stage"] = fix_stage(d["stage"])
    d["owner"] = canon(d["owner"], REGION_OWNER.values()) or d["owner"]

# ---------------------------------------------------------------- 2. dedupe + merge
merges = []
conflicts = []
by_domain = {}
for a in sorted(accounts, key=lambda a: a["account_id"]):
    by_domain.setdefault(a["domain"], []).append(a)

delete_ids = set()
for domain, group in by_domain.items():
    if not domain or len(group) < 2:
        continue
    survivor, dupes = group[0], group[1:]  # lowest account_id survives
    for dup in dupes:
        copied = []
        for k in acc_fields:
            if k == "account_id":
                continue
            sv, dv = survivor[k], dup[k]
            if not sv and dv:
                survivor[k] = dv
                copied.append(k)
            elif sv and dv and sv != dv:
                conflicts.append((survivor["account_id"], dup["account_id"], k, sv, dv))
        moved_c = [c["contact_id"] for c in contacts if c["account_id"] == dup["account_id"]]
        moved_d = [d["deal_id"] for d in deals if d["account_id"] == dup["account_id"]]
        for c in contacts:
            if c["account_id"] == dup["account_id"]:
                c["account_id"] = survivor["account_id"]
        for d in deals:
            if d["account_id"] == dup["account_id"]:
                d["account_id"] = survivor["account_id"]
        # only now delete the duplicate
        delete_ids.add(dup["account_id"])
        merges.append((survivor["account_id"], dup["account_id"], copied, moved_c, moved_d))

accounts = [a for a in accounts if a["account_id"] not in delete_ids]

for a in accounts:
    if a["region"] in REGION_OWNER:
        a["owner"] = REGION_OWNER[a["region"]]

# ---------------------------------------------------------------- 3. validate
account_ids = {a["account_id"] for a in accounts}
review = []
for d in deals:
    if d["stage"] == "Closed Won" and not d["amount"]:
        review.append({"record_type": "deal", "record_id": d["deal_id"], "issue": "missing_amount",
                       "note": "Closed Won with no amount; amount not guessed"})
    if d["account_id"] not in account_ids:
        review.append({"record_type": "deal", "record_id": d["deal_id"], "issue": "orphan_account",
                       "note": f"account {d['account_id']} does not exist"})
acct_name = {a["account_id"]: a["name"] for a in accounts}
for d in deals:
    # deal names look like "<Company> - <Type>"; a different company means a likely wrong link.
    # Don't repoint it (that would be guessing); send it to a human.
    name = acct_name.get(d["account_id"])
    if name and not d["name"].lower().startswith(name.lower()):
        deal_company = d["name"].split(" - ")[0]
        review.append({"record_type": "deal", "record_id": d["deal_id"], "issue": "account_mismatch",
                       "note": f"deal names '{deal_company}' but points at {d['account_id']} '{name}'"})
for c in contacts:
    if not EMAIL_RE.match(c["email"]):
        review.append({"record_type": "contact", "record_id": c["contact_id"], "issue": "invalid_email",
                       "note": f"no recoverable email (value: '{c['email']}')"})
    if c["account_id"] not in account_ids:
        review.append({"record_type": "contact", "record_id": c["contact_id"], "issue": "orphan_account",
                       "note": f"account {c['account_id']} does not exist"})

bad_stages = [d["deal_id"] for d in deals if d["stage"] not in VALID_STAGES]
if bad_stages:
    raise SystemExit(f"Unmapped stages, add them to STAGE_ALIASES: {bad_stages}")

# ---------------------------------------------------------------- 4. report
summary = {s: [0, 0] for s in OPEN_STAGES}
for d in deals:
    if d["stage"] in summary:
        summary[d["stage"]][0] += 1
        summary[d["stage"]][1] += int(float(d["amount"] or 0))

# ---------------------------------------------------------------- write
save(CRM / "accounts.csv", acc_fields, accounts)
save(CRM / "contacts.csv", con_fields, contacts)
save(CRM / "deals.csv", deal_fields, deals)
save(CRM / "needs_review.csv", ["record_type", "record_id", "issue", "note"], review)
save(REPORTS / "pipeline_summary.csv", ["stage", "deal_count", "total_amount"],
     [{"stage": s, "deal_count": n, "total_amount": t} for s, (n, t) in summary.items()])

# ---------------------------------------------------------------- log
print("Merges:")
for s, dup, copied, mc, md in merges:
    print(f"  {s} <- {dup}: copied {copied or 'nothing'}; "
          f"{len(mc)} contacts {mc}, {len(md)} deals {md} repointed")
print("Conflicts (survivor value kept):")
for s, dup, k, sv, dv in conflicts:
    print(f"  {s} <- {dup}  {k}: kept '{sv}', dropped '{dv}'")
print("needs_review:")
for r in review:
    print(f"  {r['record_id']}  {r['issue']}  {r['note']}")
after = {"accounts": len(accounts), "contacts": len(contacts), "deals": len(deals)}
for k in before:
    print(f"{k}: {before[k]} -> {after[k]}")
