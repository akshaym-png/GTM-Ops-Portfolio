"""Check a board-commentary page covers the data flags the way SKILL.md requires.

For the page's period, using board-metrics/output/flags.csv and flag_impact.csv:
  1. Every flagged event_id in flags.csv appears on the page.
  2. Every flag group with a non-zero what-if change in the period is named in the Headline
     section (its event_ids) together with each affected metric, and every one of its non-zero
     change rows is shown (tagged flag_impact.change@...).
  3. No zero-change what-if row is shown.
  4. Every flag group with no change in the period gets a line containing its event_ids and
     "no effect".
The "all" scenario (every correction at once) isn't required on the page.

Page wording (SKILL.md sections 3 and 4):
  5. Retention: the Retention section tags cohort_arr_then, cohort_arr_now_capped,
     cohort_arr_now and grr_pct; the Headline tags grr_pct, cohort_arr_now_capped and
     cohort_arr_then (GRR explained in dollars).
  6. Wording: no loss verb (took out, lost, removed, cost, fell by, ...) right before a negative
     figure, which reads as a double negative.
  7. Definitions: no D1, D2 or D3 codes on the page; the rule goes in plain words.
  8. No-effect flags: a flag group with no change in the period doesn't show its flags.csv
     note (no flags.note tag for its event_ids and no copy of the note text). The note is
     for flags that change the month.

    python3 .claude/skills/board-commentary/scripts/check_page.py PAGE.md [--output DIR]
"""
import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from trace_numbers import DEFAULT_OUTPUT, PERIOD, read  # noqa: E402

LABELS = {"start_arr": "start ARR", "new_arr": "new ARR", "reactivation_arr": "reactivation",
          "expansion_arr": "expansion", "contraction_arr": "contraction", "churn_arr": "churn",
          "end_arr": "end ARR", "nrr_pct": "NRR", "grr_pct": "GRR"}


def section(text, title):
    m = re.search(rf"^## {re.escape(title)}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1) if m else ""


RETENTION_SECTION = ["cohort_arr_then", "cohort_arr_now_capped", "cohort_arr_now", "grr_pct"]
RETENTION_HEADLINE = ["grr_pct", "cohort_arr_now_capped", "cohort_arr_then"]
LOSS_VERB = re.compile(
    r"\b(took out|takes out|take out|lost|loses|lose|removed|removes|remove|cost|costs|"
    r"fell by|falls by|dropped by|drops by|down by|shed|a loss of)\s+\(?\s*"
    r"(?:<!--src:[^>]*-->)?-\$?\d[\d,.]*\d", re.I)
D_CODE = re.compile(r"\bD[1-3]\b")


def retention_tags(sec, period):
    return set(re.findall(rf"<!--src:retention\.(\w+)@{period}-->", sec))


def check_retention(text, period):
    fails = []
    have = retention_tags(section(text, "Retention"), period)
    for col in RETENTION_SECTION:
        if col not in have:
            fails.append(f"retention: Retention section doesn't quote retention.{col} "
                         "(GRR must be explained in dollars)")
    have = retention_tags(section(text, "Headline"), period)
    for col in RETENTION_HEADLINE:
        if col not in have:
            fails.append(f"retention: Headline doesn't quote retention.{col} "
                         "(GRR and its meaning in dollars)")
    return fails


def check_wording(text):
    return [f"wording: loss verb before a negative figure (double negative): "
            f"'{re.sub(r'<!--.*?-->', '', m.group(0))}'" for m in LOSS_VERB.finditer(text)]


def check_definitions(text):
    plain = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    return [f"definitions: '{line.strip()[:70]}' cites {', '.join(sorted(set(D_CODE.findall(line))))};"
            " put the rule in plain words" for line in plain.splitlines() if D_CODE.search(line)]


def check_no_effect_notes(text, scen, ids, notes_by_id):
    fails = []
    plain = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    for eid in ids:
        if re.search(rf"<!--src:flags\.note@{eid}-->", text):
            fails.append(f"no-effect note: {scen} has no effect this month but shows its "
                         f"flags.csv note (flags.note@{eid}); give one line with a short reason")
        elif notes_by_id.get(eid) and notes_by_id[eid] in plain:
            fails.append(f"no-effect note: {scen} has no effect this month but its flags.csv "
                         f"note for {eid} is copied onto the page; give one line with a short reason")
    return fails


def check(text, output_dir):
    fails, notes = [], []
    period = PERIOD.findall(text)
    if len(period) != 1:
        return ["page must declare its period once"], notes
    period = period[0]
    headline = re.sub(r"<!--.*?-->", "", section(text, "Headline"), flags=re.S)
    shown_tags = set(re.findall(r"<!--src:flag_impact\.change@([^>]*?)-->", text))

    flag_rows = read(output_dir / "flags.csv")
    notes_by_id = {r["event_id"]: r["note"] for r in flag_rows}
    for r in flag_rows:
        if r["event_id"] not in text:
            fails.append(f"flagged event {r['event_id']} ({r['issue']}) is not on the page")

    groups = defaultdict(lambda: {"ids": "", "rows": []})
    for r in read(output_dir / "flag_impact.csv"):
        if r["scenario"] == "all" or r["month"] != period:
            continue
        g = groups[r["scenario"]]
        g["ids"] = r["event_ids"]
        if float(r["change"]) != 0:
            g["rows"].append(r)

    for scen, g in sorted(groups.items()):
        ids = g["ids"].split()
        if g["rows"]:
            metrics = sorted({r["metric"] for r in g["rows"]})
            notes.append(f"{scen} ({' '.join(ids)}): affects {', '.join(metrics)}")
            for eid in ids:
                if eid not in headline:
                    fails.append(f"headline doesn't name {eid} ({scen}), which changes {period} figures")
            for mtr in metrics:
                if LABELS[mtr].lower() not in headline.lower():
                    fails.append(f"headline doesn't name the affected line '{LABELS[mtr]}' for {scen}")
            for r in g["rows"]:
                key = f"{scen}|{r['metric']}|{period}"
                if key not in shown_tags:
                    fails.append(f"what-if row not shown: {key} (change {r['change']})")
        else:
            notes.append(f"{scen} ({' '.join(ids)}): no effect in {period}")
            if not any(all(i in line for i in ids) and "no effect" in line.lower()
                       for line in text.splitlines()):
                fails.append(f"{scen}: needs one line with {' '.join(ids)} and 'no effect'")
            fails += check_no_effect_notes(text, scen, ids, notes_by_id)

    for key in shown_tags:
        scen, metric, month = key.split("|")
        rows = [r for r in groups.get(scen, {"rows": []})["rows"] if r["metric"] == metric]
        if month == period and not rows:
            fails.append(f"zero-change what-if row shown: {key}")
    fails += check_retention(text, period) + check_wording(text) + check_definitions(text)
    return fails, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("page")
    ap.add_argument("--output", default=str(DEFAULT_OUTPUT))
    a = ap.parse_args()
    fails, notes = check(Path(a.page).read_text(), Path(a.output))
    for n in notes:
        print(n)
    print(f"\nflag coverage and wording: {len(fails)} problems.")
    for f in fails:
        print(f"  - {f}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
