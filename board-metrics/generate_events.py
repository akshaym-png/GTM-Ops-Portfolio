"""Builds a fake billing event log for a made-up B2B SaaS company, with known problems planted on purpose.

Run from the repo root to reset events.csv:
    python3 board-metrics/generate_events.py

Fixed seed, so the same file comes out every time. ~150 customers, Jan 2025 to Nov 2026, no future dates.
Customers and company names are fictional.

PLANTED DATA ISSUES (the metric code must flag these, never silently fix them):
  1. Two duplicate events. Same customer, date, type, amounts and plan as the row before,
     under a new event_id:
       E00077 (copy of E00076, C082) and E00230 (copy of E00229, C052).
  2. One downgrade wrongly coded as a cancel + new on the same day:
       C011 Orchid Works, 2026-09-02: E00209 cancel (-2500) + E00210 new (+900).
       Really a downgrade Pro 2500 -> Growth 900 (-1600).
  3. One annual plan entered as a one-month spike at 12x MRR (new at 12x, then a
     "downgrade" back to the real monthly amount about a month later):
       C004 Sable Grid: E00124 new 2026-05-09 at 21,600 (12 x 1,800), then E00152
       "downgrade" 2026-06-09 of -19,800 back to 1,800.
  4. Two events whose mrr_after doesn't match the running total (previous mrr_after + mrr_change):
       E00041 (C042, mrr_after 4600, should be 3600) and E00094 (C032, mrr_after 90,
       should be 900).

  What a running-total check (previous mrr_after + mrr_change vs this mrr_after) will show:
    - E00041 and E00094, plus the next event for the same customer (E00058, E00186), which
      was computed from the true total and so disagrees with the typo before it.
    - The duplicates E00077 and E00230, whose mrr_change is applied twice. Dedupe first.
  Issues 2 and 3 keep running totals consistent, so that check alone won't find them.

  These IDs hold for this seed and code. If you change either, rerun with --show-planted
  and update this list.
"""
import csv
import random
from datetime import date
from pathlib import Path

random.seed(2025)
OUT = Path(__file__).parent / "events.csv"
START, END = date(2025, 1, 1), date(2026, 11, 30)
N_CUSTOMERS = 150

# Monthly list price per seat-pack, by tier.
PLANS = ["Starter", "Growth", "Pro", "Enterprise"]
PRICE = {"Starter": 300, "Growth": 900, "Pro": 2500, "Enterprise": 7500}
PLAN_WEIGHTS = [45, 30, 18, 7]

P_UPGRADE, P_DOWNGRADE, P_CANCEL, P_REACTIVATE = 0.05, 0.025, 0.025, 0.06

PREFIX = ["Amber", "Basil", "Cedar", "Delta", "Ember", "Fable", "Garnet", "Harbor", "Indigo", "Juno",
          "Kite", "Lumen", "Marlow", "Nettle", "Orchid", "Pike", "Quill", "Rook", "Sable", "Tansy"]
SUFFIX = ["Ledger", "Works", "Labs", "Freight", "Health", "Metrics", "Cloud", "Grid"]


def months():
    y, m = START.year, START.month
    while date(y, m, 1) <= END:
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def rand_day(y, m, after=None):
    lo = after.day + 1 if after and (after.year, after.month) == (y, m) else 1
    if lo > 28:
        return None
    return date(y, m, random.randint(lo, 28))


def simulate(cid, name):
    """One customer's history. Running totals are correct here; planting happens later."""
    all_months = list(months())
    # Later start months are more likely, so the company grows.
    start_idx = random.choices(range(len(all_months) - 1), weights=range(1, len(all_months)))[0]
    tier = random.choices(range(4), weights=PLAN_WEIGHTS)[0]
    seats = random.randint(1, 4)
    events, mrr, last_plan = [], 0, None

    def add(d, etype, new_mrr, plan):
        nonlocal mrr
        events.append({"customer_id": cid, "customer_name": name, "event_date": d,
                       "event_type": etype, "mrr_change": new_mrr - mrr,
                       "mrr_after": new_mrr, "plan": plan})
        mrr = new_mrr

    y, m = all_months[start_idx]
    d = rand_day(y, m)
    add(d, "new", PRICE[PLANS[tier]] * seats, PLANS[tier])
    for y, m in all_months[start_idx + 1:]:
        r = random.random()
        if mrr > 0:
            if r < P_CANCEL:
                last_plan = (tier, seats)
                add(rand_day(y, m), "cancel", 0, PLANS[tier])
            elif r < P_CANCEL + P_UPGRADE:
                if tier < 3 and random.random() < 0.5:
                    tier += 1
                else:
                    seats += 1
                add(rand_day(y, m), "upgrade", PRICE[PLANS[tier]] * seats, PLANS[tier])
            elif r < P_CANCEL + P_UPGRADE + P_DOWNGRADE:
                if seats > 1:
                    seats -= 1
                elif tier > 0:
                    tier -= 1
                else:
                    continue
                add(rand_day(y, m), "downgrade", PRICE[PLANS[tier]] * seats, PLANS[tier])
        elif r < P_REACTIVATE:
            tier, seats = last_plan
            add(rand_day(y, m), "reactivate", PRICE[PLANS[tier]] * seats, PLANS[tier])
    return events


def main():
    names = [f"{p} {s}" for s in SUFFIX for p in PREFIX]
    random.shuffle(names)
    by_customer = {}
    for i in range(N_CUSTOMERS):
        cid = f"C{i + 1:03d}"
        by_customer[cid] = simulate(cid, names[i])

    planted = {}

    # 3. Annual plan as a one-month 12x spike: a Growth customer whose next event is 2+ months out.
    for cid, evs in by_customer.items():
        first = evs[0]
        nxt = evs[1]["event_date"] if len(evs) > 1 else END
        if (first["plan"] == "Growth" and first["event_date"] < date(2026, 6, 1)
                and (nxt.year * 12 + nxt.month) - (first["event_date"].year * 12 + first["event_date"].month) >= 3):
            monthly = first["mrr_after"]
            first.update(mrr_change=monthly * 12, mrr_after=monthly * 12)
            fd = first["event_date"]
            ny, nm = (fd.year + 1, 1) if fd.month == 12 else (fd.year, fd.month + 1)
            evs.insert(1, {**first, "event_date": date(ny, nm, fd.day), "event_type": "downgrade",
                           "mrr_change": monthly - monthly * 12, "mrr_after": monthly})
            planted["annual"] = cid
            break

    # 2. A downgrade split into cancel + new on the same day.
    for cid, evs in by_customer.items():
        if cid in planted.values():
            continue
        idx = next((i for i, e in enumerate(evs) if e["event_type"] == "downgrade"), None)
        if idx is not None:
            e, before = evs[idx], evs[idx - 1]
            cancel = {**e, "event_type": "cancel", "mrr_change": -before["mrr_after"],
                      "mrr_after": 0, "plan": before["plan"]}
            new = {**e, "event_type": "new", "mrr_change": e["mrr_after"]}
            evs[idx:idx + 1] = [cancel, new]
            planted["split"] = cid
            break

    # Flatten, sort by date, assign ids.
    rows = sorted((e for evs in by_customer.values() for e in evs),
                  key=lambda e: (e["event_date"], e["customer_id"]))

    # 1. Two duplicates, inserted right after the original (picked from upgrades, spread apart).
    upgrades = [i for i, e in enumerate(rows)
                if e["event_type"] == "upgrade" and e["customer_id"] not in planted.values()]
    for i in sorted([upgrades[len(upgrades) // 4], upgrades[3 * len(upgrades) // 4]], reverse=True):
        rows.insert(i + 1, dict(rows[i], _dup=True))

    for n, e in enumerate(rows, 1):
        e["event_id"] = f"E{n:05d}"
    planted["dups"] = [e["event_id"] for e in rows if e.get("_dup")]

    # 4. Two mrr_after typos on clean, non-final upgrade/new rows of untouched customers.
    touched = {planted.get("annual"), planted.get("split")} | {e["customer_id"] for e in rows if e.get("_dup")}
    last_idx = {e["customer_id"]: i for i, e in enumerate(rows)}
    candidates = [i for i, e in enumerate(rows)
                  if e["event_type"] == "upgrade" and e["customer_id"] not in touched
                  and last_idx[e["customer_id"]] != i]
    bad = [candidates[len(candidates) // 3], candidates[2 * len(candidates) // 3]]
    rows[bad[0]]["mrr_after"] += 1000          # off by a round number
    s = str(rows[bad[1]]["mrr_after"])         # transposed first two digits
    rows[bad[1]]["mrr_after"] = int(s[1] + s[0] + s[2:]) if s[0] != s[1] else rows[bad[1]]["mrr_after"] + 90
    planted["bad_after"] = [rows[i]["event_id"] for i in bad]

    assert max(e["event_date"] for e in rows) <= END
    cols = ["event_id", "customer_id", "customer_name", "event_date", "event_type",
            "mrr_change", "mrr_after", "plan"]
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for e in rows:
            w.writerow({**e, "event_date": e["event_date"].isoformat()})
    print(f"wrote {len(rows)} events to {OUT.name}")
    return planted


if __name__ == "__main__":
    import sys
    p = main()
    if "--show-planted" in sys.argv:
        print(p)
