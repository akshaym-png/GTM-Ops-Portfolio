"""Trace every number on a board-commentary page back to the exact CSV cell it claims to be.

Each figure on the page carries a source tag right before it:

    <!--src:bridge.end_arr@2026-11-->$6,733,200
    <!--src:retention.nrr_pct@2026-11-->121.3%
    <!--src:flag_impact.change@mrr_after_mismatch:C150|expansion_arr|2026-11-->+$12,000
    <!--src:flags.note@E00075-->mrr_after is 23500 but ...<!--/src-->

file.column@key names one cell: key is the month for bridge and retention, scenario|metric|month
for flag_impact, and event_id for flags (whose note must match word for word). The page also
declares its period once: <!--period:2026-11-->.

Fails (exit 1) if a shown value doesn't equal its cell, a tag names a cell that doesn't exist,
a tag's month isn't the page's period, or any number on the page has no tag. Allowed untagged:
event and customer ids, dates, months, D1-D3 and file names.

    python3 .claude/skills/board-commentary/scripts/trace_numbers.py PAGE.md [--output DIR]
"""
import argparse
import csv
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
DEFAULT_OUTPUT = REPO / "board-metrics" / "output"

MONTH = r"\d{4}-\d{2}"
VALUE = rf"{MONTH}\b|[+-]?\$?\d+(?:,\d{{3}})*(?:\.\d+)?%?"  # month first, so 2025-11 isn't read as 2025
NUM_TAG = re.compile(r"<!--src:(\w+)\.(\w+)@([^>]*?)-->(" + VALUE + r")")
NOTE_TAG = re.compile(r"<!--src:flags\.note@(E\d{5})-->(.*?)<!--/src-->", re.S)
ANY_TAG = re.compile(r"<!--src:[^>]*-->")
PERIOD = re.compile(r"<!--period:(" + MONTH + r")-->")
ALLOWED = [r"\bE\d{5}\b", r"\bC\d{3}\b", r"\b\d{4}-\d{2}-\d{2}\b", r"\b\d{4}-\d{2}\b",
           r"\bD[1-3]\b", r"[\w./-]+\.(?:csv|md|py|sql)\b"]


def read(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def load(output_dir):
    """{(file, column, key): cell} for every cell the page may cite."""
    cells = {}
    for r in read(output_dir / "bridge.csv"):
        for k, v in r.items():
            cells[("bridge", k, r["month"])] = v
    for r in read(output_dir / "retention.csv"):
        for k, v in r.items():
            cells[("retention", k, r["month"])] = v
    for r in read(output_dir / "flag_impact.csv"):
        key = f"{r['scenario']}|{r['metric']}|{r['month']}"
        for k in ("reported", "if_corrected", "change"):
            cells[("flag_impact", k, key)] = r[k]
    for r in read(output_dir / "flags.csv"):
        cells[("flags", "note", r["event_id"])] = r["note"]
    return cells


def as_number(s):
    try:
        return Decimal(s.replace("$", "").replace(",", "").replace("%", "").replace("+", ""))
    except InvalidOperation:
        return None


def key_month(file, key):
    if file in ("bridge", "retention"):
        return key
    if file == "flag_impact":
        return key.split("|")[-1]
    return None


def trace(page_text, cells):
    """Return (lines, failures). Each line describes one traced figure."""
    lines, fails = [], []
    periods = PERIOD.findall(page_text)
    if len(periods) != 1:
        fails.append(f"page must declare its period once with <!--period:YYYY-MM--> (found {len(periods)})")
        return lines, fails
    period = periods[0]
    lines.append(f"period {period}")

    for eid, shown in NOTE_TAG.findall(page_text):
        cell = cells.get(("flags", "note", eid))
        ok = cell is not None and shown.strip() == cell
        lines.append(f"{'OK  ' if ok else 'FAIL'} flags.note@{eid}")
        if not ok:
            fails.append(f"flags.note@{eid}: page text differs from flags.csv "
                         f"({'no such event_id' if cell is None else repr(cell)})")
    rest = NOTE_TAG.sub(" ", page_text)

    for file, col, key, shown in NUM_TAG.findall(rest):
        label = f"{file}.{col}@{key}"
        cell = cells.get((file, col, key))
        if cell is None:
            lines.append(f"FAIL {label}: shown {shown}, no such cell")
            fails.append(f"{label}: no such cell")
            continue
        if re.fullmatch(MONTH, cell):
            ok = shown == cell
        else:
            ok = as_number(shown) is not None and as_number(shown) == as_number(cell)
        m = key_month(file, key)
        wrong_month = m is not None and m != period
        status = "OK  " if ok and not wrong_month else "FAIL"
        lines.append(f"{status} {label}: shown {shown}, cell {cell}"
                     + (f" (month {m} is not the period {period})" if wrong_month else ""))
        if not ok:
            fails.append(f"{label}: shown {shown} but the cell is {cell}")
        if wrong_month:
            fails.append(f"{label}: month {m} is not the page period {period}")

    # Any tag that didn't parse as a figure is an error, then look for untagged numbers.
    leftover = NUM_TAG.sub(" ", rest)
    for t in ANY_TAG.findall(leftover):
        fails.append(f"tag not followed by a figure, or malformed: {t}")
    plain = PERIOD.sub(" ", ANY_TAG.sub(" ", leftover))
    for pat in ALLOWED:
        plain = re.sub(pat, " ", plain)
    for n, line in enumerate(plain.splitlines(), 1):
        for m in re.finditer(r"\d[\d,.]*", line):
            fails.append(f"untagged number {m.group()!r} on line {n}: {line.strip()[:90]}")
    return lines, fails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("page")
    ap.add_argument("--output", default=str(DEFAULT_OUTPUT), help="board-metrics/output folder")
    a = ap.parse_args()
    lines, fails = trace(Path(a.page).read_text(), load(Path(a.output)))
    for line in lines:
        print(line)
    figures = sum(1 for l in lines if l.startswith(("OK", "FAIL")))
    print(f"\n{figures} figures traced, {len(fails)} problems.")
    for f in fails:
        print(f"  - {f}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
