# Board metrics pack

I directed and reviewed this project, and Claude Code wrote the code, SQL and tests. I wrote the metric definitions and the rules, made the calls the definitions left open, and checked the output at each step.

## The problem

A board pack has to get two things right. The numbers have to be correct, and the commentary has to say what happened, including the bad news. Both can go wrong without anyone noticing. A typo in the billing system can sit inside ARR for months. A write-up can lead with expansion and push churn into a footnote. I wanted to build a pack where every number on the page traces back to one cell, and where the page fails a check if it leaves out a known data problem.

## What I built

Everything runs on a made-up B2B SaaS company.

1. **Billing log.** `events.csv` has one row per new customer, upgrade, downgrade, cancel or reactivation. A seeded script generates it and plants four kinds of data issues on purpose.
2. **Metrics.** SQL in DuckDB turns the log into a monthly ARR bridge (start, new, reactivation, expansion, contraction, churn, end) plus trailing-year NRR and GRR. `DEFINITIONS.md` says what each metric means. It also records three calls I had to make: reactivations get their own line instead of counting as new ARR, retention follows a fixed cohort of customers, and each customer's changes in a month net to one movement.
3. **Flags with dollar impact.** `sql/flags.sql` flags suspicious events. `flag_impact.py` corrects each flag on a temp copy of the log, reruns the same SQL and records how far every metric would move. The real log and the reported numbers never change, and every flag stays open.
4. **Commentary.** A Claude Code skill (`.claude/skills/board-commentary/`) writes a one-page commentary for a month. Every figure on the page has a hidden tag naming the CSV cell it came from. Two scripts check the page, and the clean copy for the deck only gets written if both pass.

`check.py` referees the numbers. `trace_numbers.py` and `check_page.py` referee the page.

## Results

`check.py` passes 6 of 6:

- The bridge ties in all 23 months.
- Each month's end matches the next month's start.
- `flags.sql` catches all 8 planted events and nothing else.
- GRR never goes over 100%.
- A separate Python recompute matches end ARR.
- With no corrections applied, the what-if engine reproduces the reported numbers.

The skill's test suite passes 20 of 20, including on a fresh clone with only committed files.

**One January typo, wrong numbers through November.** On 2026-01-09, an upgrade for customer C150 (E00075) went into the log with the wrong balance. The flag note reads: "mrr_after is 23500 but the running total of mrr_change is 22500 (off by 1000)".

That one cell overstated January expansion ($222,000 reported, $210,000 corrected). The bridge reads balances, so the error carried forward. End ARR was $12,000 too high every month from January through October 2026, and start ARR was $12,000 too high from February through November. It also moved NRR in September (87.7% reported, 86.9% corrected) and October (131.0% vs 129.9%).

In November, a new upgrade (E00270, 2026-11-16) reset C150's balance to the right number. November's end ARR came out correct. Start ARR was still too high, though, and the upgrade got measured from the wrong starting balance, so expansion came out too low. This is that part of the November page, from the clean copy:

> **mrr_after mismatch, C150, E00075.** mrr_after is 23500 but the running total of mrr_change is 22500 (off by 1000). The wrong balance carries forward until E00270 on 2026-11-16 resets it, so it lands in this month's start and expansion.
>
> | Metric | Reported | If corrected | Change |
> |---|---:|---:|---:|
> | Start ARR | $5,898,000 | $5,886,000 | -$12,000 |
> | Expansion | $531,600 | $543,600 | +$12,000 |

The page's headline names this flag and both lines it moves. `check_page.py` fails the page if it doesn't.

## What it doesn't prove

The data is fake. A script wrote the log and planted the issues, so the flags catch the four kinds of problems I knew to plant. Real billing data will have problems I didn't think of.

The what-if corrections follow simple rules: drop the duplicate, rebuild the balance from the running total, and so on. They're reasonable guesses at the right number, not confirmed fixes.

Some of the skill's rules are only instructions to Claude, and no script enforces them. These four matter most:

- Stop and write nothing if `check.py` fails. The tests prove `check.py` fails when the SQL is broken. They don't prove Claude stops.
- Don't claim causes the data doesn't show.
- Don't explain GRR only as "expansion covered the losses", which hides the churn.
- Say on the page that the what-ifs are what-ifs and every flag stays open.

## How to run it

From the repo root:

    python3 -m venv .venv
    .venv/bin/pip install -r board-metrics/requirements.txt
    .venv/bin/python board-metrics/run.py      # writes board-metrics/output/*.csv
    .venv/bin/python board-metrics/check.py    # must exit 0
    bash .claude/skills/board-commentary/tests/run_tests.sh

To write a page, ask Claude Code for board commentary on a month, like "board commentary for 2026-11". The skill runs `run.py` and `check.py`, and it is told to stop if `check.py` fails. Otherwise it writes `board-metrics/output/commentary-2026-11.md`, checks it, and saves `commentary-2026-11.clean.md` for the deck. `output/` is gitignored, so pages stay local.

## What I'd do next

- Move the instruction-only rules above into `check_page.py` where a script can check them, starting with the what-if sentence.
- Run the pack on a billing export shaped like a real one, to find the issue types I didn't plant.
- Add logo churn next to revenue churn. `DEFINITIONS.md` allows it, but the pack doesn't compute it yet.
