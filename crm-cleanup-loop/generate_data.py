"""Builds a fake B2B SaaS CRM with known problems planted on purpose.

Run it any time to reset crm/ and reports/ back to the messy starting point:
    python3 generate_data.py

Same seed = same data every time, so every loop run starts from the same mess.
"""
import csv
import random
from pathlib import Path

random.seed(42)
ROOT = Path(__file__).parent
CRM = ROOT / "crm"
REPORTS = ROOT / "reports"
CRM.mkdir(exist_ok=True)
REPORTS.mkdir(exist_ok=True)

REGION_OWNER = {"NA-East": "Priya Shah", "NA-West": "Marcus Lee", "EMEA": "Sofia Romero"}
OPEN_STAGES = ["Discovery", "Demo", "Proposal", "Negotiation"]
INDUSTRIES = ["Fintech", "Healthtech", "Logistics", "Martech", "HR Tech", "Devtools", "Proptech"]
FIRST = ["Dana", "Tom", "Aisha", "Leo", "Maya", "Ravi", "Chloe", "Sam", "Nina", "Omar",
         "Grace", "Ben", "Lena", "Jai", "Elena", "Kofi", "Hana", "Noah", "Ines", "Wes"]
LAST = ["Kim", "Ruiz", "Patel", "Novak", "Chen", "Okafor", "Silva", "Brooks", "Haas", "Ito"]
TITLES = ["VP Sales", "RevOps Manager", "Head of Growth", "CFO", "COO", "Sales Ops Lead", "CEO"]

NAMES = ["Brightpath", "Nimbus Labs", "Corvid Health", "Tallyhq", "Ferrow", "Quillstack",
         "Lumenrail", "Orbitly", "Pinegrove", "Kestrel AI", "Halcyon Pay", "Driftwood",
         "Ample Freight", "Sunder", "Mosaic HR", "Vantra", "Cobalt Desk", "Juniper Ops",
         "Northwind Data", "Rallypoint", "Saffron Labs", "Tidepool", "Upland Grid", "Verity",
         "Wavelet", "Yardstick", "Zephyr Cloud", "Arcadia Med", "Basalt", "Cinder",
         "Delta Ledger", "Ember", "Fathom", "Gridlock", "Harbor IQ", "Inkwell", "Jetstream",
         "Keystone HR", "Lattice Freight", "Meridian", "Nova Claims", "Onyx", "Parallax",
         "Quarry", "Redwood Pay", "Signal Path", "Trellis", "Umbra", "Vesper", "Willow"]


def domain_of(name):
    return name.lower().replace(" ", "") + ".io"


# ---- accounts: 50 real companies ----
accounts = []
for i, name in enumerate(NAMES, start=1):
    region = random.choice(list(REGION_OWNER))
    accounts.append({
        "account_id": f"A{i:03d}",
        "name": name,
        "domain": domain_of(name),
        "industry": random.choice(INDUSTRIES),
        "region": region,
        "employees": random.choice([25, 60, 120, 250, 480, 900, 1500]),
        "owner": REGION_OWNER[region],
    })

# PROBLEM 1: 4 duplicate accounts (same domain, messy name), ids A051-A054
dupes = [(2, "NIMBUS LABS"), (11, "Halcyon Pay, Inc."), (24, "verity"), (38, "Keystone HR Inc")]
for j, (src, messy) in enumerate(dupes, start=51):
    a = dict(accounts[src - 1])
    a["account_id"] = f"A{j:03d}"
    a["name"] = messy
    a["owner"] = ""
    accounts.append(a)

# PROBLEM 2: 6 accounts with no owner (on top of the dupes above)
for idx in [4, 9, 17, 29, 33, 46]:
    accounts[idx - 1]["owner"] = ""

# ---- contacts: 80 ----
contacts = []
for i in range(1, 81):
    acct = random.choice(accounts[:50])
    f, l = random.choice(FIRST), random.choice(LAST)
    contacts.append({
        "contact_id": f"C{i:03d}",
        "account_id": acct["account_id"],
        "first_name": f,
        "last_name": l,
        "title": random.choice(TITLES),
        "email": f"{f.lower()}.{l.lower()}@{acct['domain']}",
    })
# some contacts hang off duplicate accounts
for cid, dup_id in [(5, "A051"), (22, "A052"), (40, "A053"), (61, "A054")]:
    dup = next(a for a in accounts if a["account_id"] == dup_id)
    c = contacts[cid - 1]
    c["account_id"] = dup_id
    c["email"] = f"{c['first_name'].lower()}.{c['last_name'].lower()}@{dup['domain']}"

# PROBLEM 3: 3 bad emails (2 fixable, 1 not)
contacts[11]["email"] = contacts[11]["email"].replace("@", "@@")       # fixable
contacts[33]["email"] = " " + contacts[33]["email"].upper() + " "      # fixable
contacts[57]["email"] = "n/a"                                          # not fixable

# ---- deals: 60 ----
deals = []
for i in range(1, 61):
    acct = random.choice(accounts[:50])
    stage = random.choices(OPEN_STAGES + ["Closed Won", "Closed Lost"], weights=[3, 3, 2, 2, 2, 1])[0]
    deals.append({
        "deal_id": f"D{i:03d}",
        "account_id": acct["account_id"],
        "name": f"{acct['name']} - {random.choice(['New Biz', 'Expansion', 'Renewal'])}",
        "stage": stage,
        "amount": random.choice([12000, 18000, 24000, 36000, 48000, 60000, 90000]),
        "close_date": f"2026-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}",
        "owner": acct["owner"] or REGION_OWNER[acct["region"]],
    })
for did, dup_id in [(7, "A051"), (19, "A052"), (44, "A054")]:
    deals[did - 1]["account_id"] = dup_id

# PROBLEM 4: 4 deals with stages that aren't real
for did, bad in [(3, "closed won"), (14, "Negotiaton"), (27, "Demo "), (50, "Prospecting")]:
    deals[did - 1]["stage"] = bad

# PROBLEM 5: 3 Closed Won deals with no amount (can't be fixed from the data)
won = [d for d in deals if d["stage"] == "Closed Won"]
for d in won[:3]:
    d["amount"] = ""

# PROBLEM 6: 2 deals pointing at accounts that don't exist
deals[30]["account_id"] = "A099"
deals[55]["account_id"] = "A120"


def write(path, rows):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


write(CRM / "accounts.csv", accounts)
write(CRM / "contacts.csv", contacts)
write(CRM / "deals.csv", deals)

# PROBLEM 7: a stale pipeline report that doesn't match the deals
stale = [{"stage": s, "deal_count": random.randint(5, 12), "total_amount": random.randint(2, 6) * 100000}
         for s in OPEN_STAGES]
write(REPORTS / "pipeline_summary.csv", stale)

# empty review queue (header only)
with open(CRM / "needs_review.csv", "w", newline="") as fh:
    csv.writer(fh).writerow(["record_type", "record_id", "issue", "note"])

print("Reset done: crm/ and reports/ are back to the messy starting point.")
