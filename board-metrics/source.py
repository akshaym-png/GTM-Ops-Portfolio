"""Where the billing log comes from. Default: board-metrics/events.csv (the committed reference).
`--source sheet`: board-metrics/pulled/events.csv, the last pull of the Google Sheet accepted by
validate_pull.py. Outputs for a sheet run go to output/sheet/ so they never overwrite output/.
`--events-dir DIR` points at any folder holding an events.csv (used by the tests); it implies
the sheet rules (planted issues reported, not required) and writes output to DIR/output/.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def resolve(argv=None):
    """Return (events_dir, out_dir, strict). strict=True only for the local reference log."""
    argv = sys.argv[1:] if argv is None else argv
    if "--events-dir" in argv:
        d = Path(argv[argv.index("--events-dir") + 1]).resolve()
        return d, d / "output", False
    if "--source" in argv:
        src = argv[argv.index("--source") + 1]
        if src == "sheet":
            return HERE / "pulled", HERE / "output" / "sheet", False
        if src != "local":
            sys.exit(f"unknown --source {src!r}: use local or sheet")
    return HERE, HERE / "output", True


def require_log(events_dir):
    f = events_dir / "events.csv"
    if not f.exists():
        sys.exit(f"no billing log at {f}. For --source sheet, pull the Sheet and run "
                 f"validate_pull.py first.")
    return f
