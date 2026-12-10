---
name: board-commentary
description: Use when asked for board commentary, a CFO narrative, or a one-page write-up of the board-metrics results (ARR bridge, NRR/GRR, data flags). Runs board-metrics/run.py and check.py, stops if check.py fails, and writes one page using only numbers that appear in board-metrics/output/*.csv, with every open data flag and its what-if impact listed.
---

# Board commentary

One page a CFO could put in a board deck, for one month of the board-metrics pack. Read
`board-metrics/CLAUDE.md` first: its rules apply here (all math in code, never touch `events.csv`).

## 1. Run, then stop if the referee fails

From the repo root:

```
.venv/bin/python board-metrics/run.py
.venv/bin/python board-metrics/check.py
```

If either exits non-zero: **stop**. Paste the full output, say the commentary wasn't written, and
don't fix anything. Use the exit code only; don't parse the printed text.

## 2. Inputs

Only `board-metrics/output/bridge.csv`, `retention.csv`, `flags.csv` and `flag_impact.csv`.
Period: the latest month in `bridge.csv`, unless the user names a month that's in both
`bridge.csv` and `retention.csv` (retention starts 2026-01). If it isn't, say so and stop.

## 3. Number rules

- Every figure is copied from one CSV cell. No sums, differences, growth rates, averages or
  rounding. Format ARR with $ and commas (`$6,733,200`, `-$37,200`, change as `+$12,000`), and
  percentages as the CSV gives them (`121.3%`, change `-1.1 pts`).
- Every figure gets a source tag right before it (syntax in `scripts/trace_numbers.py`):
  `<!--src:bridge.end_arr@2026-11-->$6,733,200`. Comparisons in words are fine if both figures
  are quoted and tagged.
- No other numbers in the text (write "the trailing-year cohort", not "12 months").
- A negative figure keeps its minus (`-$211,200`), so never put it after a loss verb (took out,
  lost, removed, cost, fell by, dropped by, a loss of). Use a neutral frame: "Churn was -$211,200".

## 4. Definitions and retention

Link `board-metrics/DEFINITIONS.md` once, in the source line. Read it, and where one of its
decisions matters on the page, put the rule in plain words for a board reader. Never write the
codes D1, D2 or D3 on the page. `example.md` shows the tone.

Always explain GRR in dollars, from `retention.csv`:
- Retention section: quote `cohort_arr_then` (what the cohort paid at the end of the base month),
  `cohort_arr_now_capped` (what it pays now, counting no customer above its starting ARR: what's
  left before any expansion, which gives GRR) and `cohort_arr_now` (with expansion, which gives NRR).
  The cohort is the customers paying at the end of the base month, not "in" it.
- Headline: GRR and its meaning in one sentence, with `cohort_arr_now_capped` and
  `cohort_arr_then` (see `example.md`).
- Don't state the loss as one figure (then minus capped): that's a computed number (section 3).
  Quote both figures.
- Never explain GRR or NRR only by saying expansion covered the losses.

## 5. Flags

Every `flags.csv` row appears. Group them as `flag_impact.csv` does (scenario = issue:customer).
- A group with a non-zero `change` in the period: one block with its `flags.csv` note (tagged
  `flags.note`, word for word) and only its **non-zero** what-if rows for the period: metric,
  reported, if corrected, change. Name it in the headline with the affected lines, whatever the
  event's date (a January typo can move November's start ARR).
- A group with no change in the period: one line, no block and no note. The line has the
  customer, its event_ids, "no effect" on that month's figures, and a reason of 12 words or
  fewer (for C004 in its own month, the netting rule in `DEFINITIONS.md`, in plain words).
  Never include its `flags.csv` note: `check_page.py` fails the page if you do. Don't call it
  "not adjusted". `example.md` shows both kinds.
- Say the what-ifs are what-ifs: reported figures and `events.csv` are unchanged, and every flag
  stays open in the log. Never drop or soften a flag.

## 6. Write and save

Fill `template.md`, using `example.md` for tone, tagging and the GRR sentence. Don't open earlier
pages (`board-metrics/output/commentary-*.md`) or `tests/fixtures/`: their numbers and wording
belong to other months. Apply the `humanize` skill to the prose only; tags, figures, event_ids and
file names stay as they are. Save as `board-metrics/output/commentary-{YYYY-MM}.md` (gitignored).

## 7. Self-check, then the clean copy

```
python3 .claude/skills/board-commentary/scripts/trace_numbers.py board-metrics/output/commentary-YYYY-MM.md
python3 .claude/skills/board-commentary/scripts/check_page.py   board-metrics/output/commentary-YYYY-MM.md
python3 .claude/skills/board-commentary/scripts/strip_tags.py   board-metrics/output/commentary-YYYY-MM.md
```

Both checks must exit 0; on a failure fix the page, never a CSV. `check_page.py` also checks
the GRR dollar figures (section 4), loss verbs before a minus (section 3), D-codes (section 4)
and notes on no-effect flags (section 5). `strip_tags.py` refuses unless
both pass and writes `commentary-YYYY-MM.clean.md`, the copy for the deck. Paste all three outputs
and the clean page in the hand-back.
