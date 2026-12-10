"""Tests for the Sheet pull gate, on scratch copies only (never the Sheet, never events.csv).

    .venv/bin/python board-metrics/tests/sheet_pull_tests.py

Runs from a fresh clone: no Sheet, no pulled/ folder, no approvals log needed. The "last
accepted pull" is a temp copy of the committed board-metrics/events.csv written the way the Sheet
exports it (CRLF, no final newline). Checks:
  T1 one 1200 changed to 12000        -> compare_logs.py fails and names the cell
  T2 one valid new row added          -> validate_pull accepts it as new; run.py + check.py pass
  T3 one past row edited              -> validate_pull stops (exit 2) and prints old -> new
  T4 one past row deleted             -> validate_pull stops (exit 2), row named
  T5 a column added                   -> validate_pull stops (exit 1), header cell named
  T6 a date broken (1/21/2025)        -> validate_pull stops (exit 1), cell named
  T7 the two pulls differ             -> validate_pull stops (exit 1)
  T8 revision changed during the pull -> validate_pull stops (exit 1)
Approvals (in a copy of the scripts under a temp folder, so the real approvals/ log is never
read or written). Fixtures: E00002 half-fixed (mrr_change 900 -> 1400 only) and fully fixed
(mrr_change and mrr_after both -> 1400). Approval entries for the gate 3 tests are written into
the temp log directly. approve.py refuses without a terminal (T16); T17/T18 give it a simulated
one (a pty), so the suite itself shows that a program, not only a person, can drive approve.py:
  T9  both cells changed, only mrr_change approved   -> validate_pull stops (exit 2), names mrr_after
  T10 approve.py with a blank reason                 -> refused (exit 1), log untouched
  T11 approve.py with the wrong old value            -> refused (exit 1), log untouched; a log entry
                                                        with the wrong old value doesn't pass gate 3
  T12 half-fixed row                                 -> preview warns HALF-FIXED E00002; approve.py
                                                        refuses without --accept-warnings
  T14 an old log entry edited, or one removed        -> validate_pull stops (exit 1)
  T15 both cells approved                            -> accepted (exit 0), manifest lists both
  T16 approve.py, all valid + --accept-warnings,     -> refused (exit 1): no terminal; log untouched
      run without a terminal (as Claude would)
  T17 approve.py on a simulated terminal (pty),     -> approved (exit 0), exactly one entry in the
      'E00002' typed at the prompt                     temp log, with the right fields (pull_file
                                                        is the file name only, no folder)
  T18 same, 'E00003' typed                           -> refused (exit 1), temp log not created
      (T17/T18 run only on the temp copy; approve_tty refuses any folder outside the temp dir.)
Exit 0 only if every test passes.
"""
import csv
import hashlib
import io
import json
import os
import pty
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

BM = Path(__file__).resolve().parent.parent
PY = sys.executable
REFERENCE = BM / "events.csv"  # committed; the tests' "last accepted pull" is built from it
BASE = None  # set in main(): temp Sheet-shaped copy of REFERENCE
results = []


def run(*args):
    # stdin=DEVNULL: never hand a terminal to a child, even when a person runs the tests.
    p = subprocess.run([PY, *map(str, args)], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)
    return p.returncode, p.stdout + p.stderr


def rows_of(path):
    with open(path, newline="") as fh:
        return list(csv.reader(fh))


def write_rows(path, rows):
    buf = io.StringIO()
    csv.writer(buf).writerows(rows)  # csv module default: CRLF, as both sources use
    Path(path).write_text(buf.getvalue().rstrip("\r\n"), newline="")  # Sheet export: no final newline


def gate(tmp, pull_a, pull_b=None, rev_after="1"):
    dest = tmp / "dest"
    if not dest.exists():
        dest.mkdir()
        shutil.copyfile(BASE, dest / "events.csv")  # last accepted pull = the reference log
    return run(BM / "validate_pull.py", pull_a, pull_b or pull_a, "--file-id", "TEST",
               "--rev-before", "1", "--rev-after", rev_after, "--dest", dest)


def test(name, ok, out):
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}")
    for line in out.strip().splitlines():
        print(f"        | {line}")
    print()


COPY = ["validate_pull.py", "approve.py", "preview_change.py", "flag_impact.py", "source.py"]


def tree(tmp):
    """A copy of the scripts + sql/ with pulled/events.csv = the reference log, Sheet-shaped."""
    t = tmp / "bm"
    t.mkdir()
    for f in COPY:
        shutil.copyfile(BM / f, t / f)
    shutil.copytree(BM / "sql", t / "sql")
    (t / "pulled").mkdir()
    shutil.copyfile(BASE, t / "pulled" / "events.csv")
    (t / "approvals").mkdir()
    return t


def log_bytes(t):
    f = t / "approvals" / "approvals.jsonl"
    return f.read_bytes() if f.exists() else None


def add_entry(t, pull, eid, column, old, new, reason="test fixture"):
    """Write a log line by hand, the shape approve.py writes (gate 3 tests only)."""
    f = t / "approvals" / "approvals.jsonl"
    n = len(f.read_text().splitlines()) if f.exists() else 0
    e = {"seq": n + 1, "approved_at": "2026-12-10T00:00:00+00:00", "approved_by": "test",
         "pull_sha256": hashlib.sha256(Path(pull).read_bytes()).hexdigest(), "event_id": eid,
         "column": column, "old": old, "new": new, "reason": reason, "warnings_accepted": [],
         "effect": {}}
    with open(f, "a") as fh:
        fh.write(json.dumps(e) + "\n")


def tgate(t, pull):
    return run(t / "validate_pull.py", pull, pull, "--file-id", "TEST", "--rev-before", "1",
               "--rev-after", "1")


def approve(t, pull, *extra, old="900", new="1400", column="mrr_change", reason="real correction"):
    return run(t / "approve.py", pull, "--event-id", "E00002", "--column", column, "--old", old,
               "--new", new, "--reason", reason, *extra)


def approval_tests(tmp, base):
    h = base[0]
    i_chg, i_after = h.index("mrr_change"), h.index("mrr_after")
    n = next(i for i, r in enumerate(base) if r[0] == "E00002")
    if base[n][i_chg] != "900" or base[n][i_after] != "900":
        test("approval fixtures: E00002 is 900/900 in the last accepted pull", False,
             f"E00002 is {base[n]}")
        return
    half = [list(r) for r in base]
    half[n][i_chg] = "1400"
    full = [list(r) for r in half]
    full[n][i_after] = "1400"
    write_rows(tmp / "half.csv", half)
    write_rows(tmp / "full.csv", full)

    # T9: both cells changed, only one approved.
    (tmp / "t9").mkdir()
    t = tree(tmp / "t9")
    add_entry(t, tmp / "full.csv", "E00002", "mrr_change", "900", "1400")
    code, out = tgate(t, tmp / "full.csv")
    test(f"T9 E00002 mrr_change approved, mrr_after changed too: stops (exit {code})",
         code == 2 and "E00002 mrr_after: 900 -> 1400" in out.split("(approved")[0]
         and "(approved #1" in out and "ACCEPTED" not in out, out)

    # T10: blank reason.
    (tmp / "t10").mkdir()
    t = tree(tmp / "t10")
    code, out = approve(t, tmp / "full.csv", "--accept-warnings", reason="   ")
    test(f"T10 approve.py with a blank reason: refused (exit {code}), log untouched",
         code == 1 and "--reason is blank" in out and log_bytes(t) is None, out)

    # T11: wrong old value, in approve.py and in a hand-written log entry.
    (tmp / "t11").mkdir()
    t = tree(tmp / "t11")
    code, out = approve(t, tmp / "half.csv", "--accept-warnings", old="800")
    ok1 = code == 1 and "--old '800' is wrong" in out and log_bytes(t) is None
    add_entry(t, tmp / "half.csv", "E00002", "mrr_change", "800", "1400")
    code2, out2 = tgate(t, tmp / "half.csv")
    ok2 = code2 == 2 and "E00002 mrr_change: 900 -> 1400" in out2 and "ACCEPTED" not in out2
    test(f"T11 wrong old value 800: approve.py refused (exit {code}), log entry ignored by gate 3 "
         f"(exit {code2})", ok1 and ok2, out + "\n--- validate_pull with a wrong-old entry ---\n" + out2)

    # T12: half-fixed row warns, and approve.py needs --accept-warnings.
    (tmp / "t12").mkdir()
    t = tree(tmp / "t12")
    pcode, pout = run(t / "preview_change.py", tmp / "half.csv")
    code, out = approve(t, tmp / "half.csv")
    test(f"T12 half-fixed E00002: preview warns (exit {pcode}); approve.py without "
         f"--accept-warnings refused (exit {code})",
         pcode == 0 and "WARNING HALF-FIXED E00002" in pout and code == 1
         and "--accept-warnings" in out and log_bytes(t) is None,
         pout + "\n--- approve.py ---\n" + out.split("== warnings")[-1])

    # T15: both cells approved -> accepted. Then T14 on that accepted state.
    (tmp / "t15").mkdir()
    t = tree(tmp / "t15")
    add_entry(t, tmp / "full.csv", "E00002", "mrr_change", "900", "1400")
    add_entry(t, tmp / "full.csv", "E00002", "mrr_after", "900", "1400")
    code, out = tgate(t, tmp / "full.csv")
    man = json.loads((t / "pulled" / "manifest.json").read_text()) if code == 0 else {}
    test(f"T15 both E00002 cells approved: accepted (exit {code}), manifest approvals_used "
         f"{man.get('approvals_used')}",
         code == 0 and man.get("approvals_used") == [1, 2] and man.get("approvals_lines") == 2, out)

    if code == 0:
        f = t / "approvals" / "approvals.jsonl"
        good = f.read_bytes()
        lines = good.decode().splitlines(keepends=True)
        f.write_text(lines[0].replace('"test fixture"', '"edited later"') + lines[1])
        c1, o1 = tgate(t, tmp / "full.csv")
        f.write_text(lines[0])
        c2, o2 = tgate(t, tmp / "full.csv")
        f.write_bytes(good)
        c3, o3 = tgate(t, tmp / "full.csv")  # restored: same pull, nothing changed -> accepted
        test(f"T14 old log entry edited: stops (exit {c1}); entry removed: stops (exit {c2}); "
             f"restored: accepted (exit {c3})",
             c1 == 1 and "an old entry was edited" in o1 and c2 == 1 and "entries were removed" in o2
             and c3 == 0, o1 + "\n---\n" + o2 + "\n---\n" + o3)

    # T16: everything valid, but no terminal -> refused. This is how a Claude run ends.
    (tmp / "t16").mkdir()
    t = tree(tmp / "t16")
    code, out = approve(t, tmp / "full.csv", "--accept-warnings")
    test(f"T16 approve.py with valid args + --accept-warnings, no terminal: refused (exit {code})",
         code == 1 and "REFUSED  no terminal" in out and log_bytes(t) is None,
         out.split("== warnings")[-1])

    # T17: simulated terminal, the right event_id typed -> exactly one entry in the temp log.
    (tmp / "t17").mkdir()
    t = tree(tmp / "t17")
    code, out = approve_tty(t, tmp / "full.csv", "E00002")
    lines = (log_bytes(t) or b"").decode().splitlines()
    e = json.loads(lines[0]) if len(lines) == 1 else {}
    test(f"T17 approve.py in a simulated terminal, 'E00002' typed: approved (exit {code}), "
         f"{len(lines)} log line(s)",
         code == 0 and "APPROVED  #1" in out and len(lines) == 1
         and (e.get("seq"), e.get("event_id"), e.get("column"), e.get("old"), e.get("new"),
              e.get("reason")) == (1, "E00002", "mrr_change", "900", "1400", "real correction")
         and e.get("pull_sha256") == hashlib.sha256((tmp / "full.csv").read_bytes()).hexdigest()
         and e.get("pull_file") == "full.csv",
         out.split("Approving E00002")[-1])

    # T18: simulated terminal, the wrong event_id typed -> refused, nothing written.
    (tmp / "t18").mkdir()
    t = tree(tmp / "t18")
    code, out = approve_tty(t, tmp / "full.csv", "E00003")
    test(f"T18 approve.py in a simulated terminal, 'E00003' typed: refused (exit {code}), "
         f"log {'untouched' if log_bytes(t) is None else 'WRITTEN'}",
         code == 1 and "cancelled" in out and log_bytes(t) is None,
         out.split("Approving E00002")[-1])


def approve_tty(t, pull, answer, timeout=120):
    """Run the temp copy of approve.py on a pseudo-terminal (stdin, stdout and /dev/tty), type
    `answer` at its prompt, return (exit code, output). Only ever on a copy under a temp folder."""
    t = Path(t).resolve()
    if t == BM or BM in t.parents or not str(t).startswith(str(Path(tempfile.gettempdir()).resolve())):
        raise RuntimeError(f"approve_tty refuses to run outside a temp copy: {t}")
    argv = [PY, str(t / "approve.py"), str(pull), "--event-id", "E00002", "--column", "mrr_change",
            "--old", "900", "--new", "1400", "--reason", "real correction", "--accept-warnings"]
    pid, fd = pty.fork()  # child: new session, the pty is its controlling terminal
    if pid == 0:
        try:
            os.execv(PY, argv)
        finally:
            os._exit(127)
    out, sent, status = b"", False, None
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        ready, _, _ = select.select([fd], [], [], 0.5)
        if ready:
            try:
                chunk = os.read(fd, 65536)
            except OSError:  # EIO once the child has closed the terminal
                chunk = b""
            if not chunk:
                break
            out += chunk
            if not sent and b"to approve this change" in out:
                os.write(fd, answer.encode() + b"\n")
                sent = True
        else:
            done, st = os.waitpid(pid, os.WNOHANG)
            if done:
                status = st
                break
    if status is None:  # terminal closed (or deadline): give the child a moment to exit
        end = time.monotonic() + (10 if time.monotonic() < deadline else 0)
        done, st = os.waitpid(pid, os.WNOHANG)
        while not done and time.monotonic() < end:
            time.sleep(0.05)
            done, st = os.waitpid(pid, os.WNOHANG)
        if not done:
            os.kill(pid, signal.SIGKILL)
            _, st = os.waitpid(pid, 0)
            out += b"\n[test: approve.py timed out and was killed]"
        status = st
    os.close(fd)
    return os.waitstatus_to_exitcode(status), out.decode(errors="replace").replace("\r\n", "\n")


def sha_or_absent(f):
    return "sha256 " + hashlib.sha256(f.read_bytes()).hexdigest() if f.exists() else "does not exist"


def main():
    global BASE
    real = [BM / "events.csv", BM / "pulled" / "events.csv", BM / "approvals" / "approvals.jsonl"]
    before = {f: sha_or_absent(f) for f in real}
    base = rows_of(REFERENCE)
    h = base[0]
    i_chg, i_after = h.index("mrr_change"), h.index("mrr_after")

    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        BASE = tmp / "base.csv"
        write_rows(BASE, base)  # the reference log as the Sheet exports it
        print(f"base: board-metrics/events.csv ({len(base) - 1} rows), Sheet-shaped copy "
              f"sha256 {hashlib.sha256(BASE.read_bytes()).hexdigest()}\n")

        # T1: one 1200 -> 12000. compare_logs must fail and say where.
        rows = [list(r) for r in base]
        n = next(i for i, r in enumerate(rows) if i and r[i_chg] == "1200")
        rows[n][i_chg] = "12000"
        write_rows(tmp / "t1.csv", rows)
        code, out = run(BM / "compare_logs.py", BM / "events.csv", tmp / "t1.csv")
        test(f"T1 {rows[n][0]} mrr_change 1200 -> 12000: compare_logs.py fails (exit {code})",
             code == 1 and f"{rows[n][0]} / mrr_change / 1200 -> 12000" in out, out)

        # T2: one valid new row appended. Test fixture only: an upgrade for the customer of the
        # last row, +100 MRR on its last mrr_after, dated on the latest date already in the log.
        rows = [list(r) for r in base]
        last = rows[-1]
        cust_last = [r for r in rows[1:] if r[1] == last[1]][-1]
        new_id = f"E{max(int(r[0][1:]) for r in rows[1:]) + 1:05d}"
        latest = max(r[3] for r in rows[1:])
        new = [new_id, last[1], last[2], latest, "upgrade", "100",
               str(int(cust_last[i_after]) + 100), cust_last[-1]]
        rows.append(new)
        write_rows(tmp / "t2.csv", rows)
        (tmp / "t2").mkdir()
        code, out = gate(tmp / "t2", tmp / "t2.csv")
        ok = code == 0 and f"1 new row(s): {new_id}" in out
        ev = tmp / "t2" / "dest"
        rc, rout = run(BM / "run.py", "--events-dir", ev)
        cc, cout = run(BM / "check.py", "--events-dir", ev)
        test(f"T2 new row {','.join(new)}: accepted, run.py exit {rc}, check.py exit {cc}",
             ok and rc == 0 and cc == 0, out + "\n--- check.py ---\n" + cout)

        # T3: edit one past row -> stop with old -> new.
        rows = [list(r) for r in base]
        old = rows[10][i_chg]
        rows[10][i_chg] = str(int(old) + 500)
        write_rows(tmp / "t3.csv", rows)
        (tmp / "t3").mkdir()
        code, out = gate(tmp / "t3", tmp / "t3.csv")
        test(f"T3 edit {rows[10][0]} mrr_change {old} -> {rows[10][i_chg]}: stops (exit {code})",
             code == 2 and f"{rows[10][0]} mrr_change: {old} -> {rows[10][i_chg]}" in out, out)

        # T4: delete one past row -> stop.
        rows = [list(r) for r in base]
        gone = rows.pop(20)
        write_rows(tmp / "t4.csv", rows)
        (tmp / "t4").mkdir()
        code, out = gate(tmp / "t4", tmp / "t4.csv")
        test(f"T4 delete {gone[0]}: stops (exit {code})",
             code == 2 and f"{gone[0]}: row disappeared" in out, out)

        # T5: add a column.
        rows = [list(r) + ([("notes")] if i == 0 else [""]) for i, r in enumerate(base)]
        write_rows(tmp / "t5.csv", rows)
        (tmp / "t5").mkdir()
        code, out = gate(tmp / "t5", tmp / "t5.csv")
        test(f"T5 add column I 'notes': stops (exit {code})",
             code == 1 and "I1: header is 'notes'" in out, out)

        # T6: break a date (Sheets-style reformat).
        rows = [list(r) for r in base]
        rows[1][3] = "1/21/2025"
        write_rows(tmp / "t6.csv", rows)
        (tmp / "t6").mkdir()
        code, out = gate(tmp / "t6", tmp / "t6.csv")
        test(f"T6 D2 date -> 1/21/2025: stops (exit {code})",
             code == 1 and "D2: event_date '1/21/2025'" in out, out)

        # T7: the two pulls differ (Sheet edited between pulls).
        (tmp / "t7").mkdir()
        code, out = gate(tmp / "t7", BASE, tmp / "t3.csv")
        test(f"T7 pull A != pull B: stops (exit {code})",
             code == 1 and "the two pulls differ" in out, out)

        # T8: revision moved during the pull.
        (tmp / "t8").mkdir()
        code, out = gate(tmp / "t8", BASE, BASE, rev_after="2")
        test(f"T8 revision 1 -> 2 during pull: stops (exit {code})",
             code == 1 and "revision changed" in out, out)

        approval_tests(tmp, base)

    # The real files were never touched.
    for f in real:
        after = sha_or_absent(f)
        same = after == before[f]
        results.append(same)
        print(f"{'unchanged' if same else 'CHANGED'}  {f.relative_to(BM)}: {after}")
    print(f"\n{sum(results)} of {len(results)} tests pass (including the 3 untouched-file checks).")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
