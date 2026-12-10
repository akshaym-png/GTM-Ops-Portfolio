"""Make the clean copy of a board-commentary page: same text, source tags removed.

Refuses (exit 1, nothing written) unless the traced page passes trace_numbers.py and
check_page.py, so the clean copy is always made from a page whose numbers were traced.
Writes PAGE.clean.md next to PAGE.md and prints its path.

    python3 .claude/skills/board-commentary/scripts/strip_tags.py PAGE.md [--output DIR]
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from trace_numbers import DEFAULT_OUTPUT, load, trace  # noqa: E402
from check_page import check  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("page")
    ap.add_argument("--output", default=str(DEFAULT_OUTPUT))
    a = ap.parse_args()
    page = Path(a.page)
    text = page.read_text()
    _, trace_fails = trace(text, load(Path(a.output)))
    page_fails, _ = check(text, Path(a.output))
    if trace_fails or page_fails:
        print(f"Not stripped: {len(trace_fails)} trace problems, {len(page_fails)} flag-coverage "
              "problems. Run trace_numbers.py and check_page.py for details.")
        sys.exit(1)
    clean = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    clean = re.sub(r"\n{3,}", "\n\n", clean).lstrip()
    out = page.with_name(page.stem + ".clean.md")
    out.write_text(clean)
    print(out)


if __name__ == "__main__":
    main()
