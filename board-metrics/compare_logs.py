"""One-time setup proof: does a Sheet export hold exactly what events.csv holds? Stdlib only.

    python3 board-metrics/compare_logs.py board-metrics/events.csv PULLED.csv

Parses both as CSV and compares the header, row count, event_id set (missing, extra, repeated)
and every cell as an exact string, row by row in file order. Prints each difference as
event_id / column / local -> sheet. Exit 0 only with zero differences. Line endings and a
missing final newline are reported but are not differences in the data.
Not part of normal runs: those use validate_pull.py (same pull twice + history check).
"""
import csv
import hashlib
import sys
from collections import Counter
from pathlib import Path


def load(path):
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    return rows[0], rows[1:]


def main(local, sheet):
    lb, sb = Path(local).read_bytes(), Path(sheet).read_bytes()
    print(f"local {local}: {len(lb)} bytes, sha256 {hashlib.sha256(lb).hexdigest()}")
    print(f"sheet {sheet}: {len(sb)} bytes, sha256 {hashlib.sha256(sb).hexdigest()}")
    if lb == sb:
        print("bytes: identical")
    else:
        print(f"bytes: differ (CRLF lines local {lb.count(b'\r\n')}, sheet {sb.count(b'\r\n')}; "
              f"ends with newline local {lb.endswith(b'\n')}, sheet {sb.endswith(b'\n')})")
    lh, lrows = load(local)
    sh, srows = load(sheet)
    diffs = []
    if lh != sh:
        diffs.append(f"header: {lh} -> {sh}")
    print(f"rows: local {len(lrows)}, sheet {len(srows)}")
    if len(lrows) != len(srows):
        diffs.append(f"row count: {len(lrows)} -> {len(srows)}")
    lids, sids = Counter(r[0] for r in lrows), Counter(r[0] for r in srows)
    for eid in sorted(lids - sids):
        diffs.append(f"{eid}: missing from sheet")
    for eid in sorted(sids - lids):
        diffs.append(f"{eid}: extra in sheet")
    for eid, n in sorted(sids.items()):
        if n > 1 and lids.get(eid, 0) != n:
            diffs.append(f"{eid}: appears {n} times in sheet")
    cells = 0
    for i, (lr, sr) in enumerate(zip(lrows, srows)):
        if len(lr) != len(sr):
            diffs.append(f"row {i + 2} ({lr[0]}): {len(lr)} cells -> {len(sr)} cells")
            continue
        for name, a, b in zip(lh, lr, sr):
            cells += 1
            if a != b:
                diffs.append(f"{lr[0]} / {name} / {a} -> {b}")
    print(f"cells compared: {cells}")
    for d in diffs:
        print(f"DIFF  {d}")
    print(f"{len(diffs)} differences")
    return 0 if not diffs else 1


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
