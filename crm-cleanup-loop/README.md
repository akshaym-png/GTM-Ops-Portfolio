# CRM cleanup loop

A practice run at loop engineering. Instead of checking Claude's work every round, I write the rule for "done" and Claude keeps working until a script proves the rule is met.

I built this after hearing Boris Cherny, the guy who created Claude Code, say he doesn't really prompt Claude anymore. Instead he writes loops that prompt it for him ([his Acquired Unplugged interview, June 2026](https://workos.com/blog/boris-cherny-claude-code-acquired-interview-takeaways)). And it's not just him. Cat Wu, Head of Product for Claude Code, has talked about the team running routines that review code, fix failing builds, and pick up tickets and draft fixes before anyone asks ([The Neuron, June 2026](https://theneuron.ai/explainer-articles/claude-code-creators-boris-cherny-and-cat-wu-explain-how-to-use-agent-loops/)). I wanted to try that on an ops problem. I followed Anthropic's guide, [Loop engineering: Getting started with loops](https://claude.com/resources/articles/getting-started-with-loops). Its big idea is that you don't hand Claude the whole job at once. You decide which part of the loop to give away (the check, the stop condition, the trigger) and keep the judgment calls for yourself. This project is the goal-based version: Claude's `/goal` command, a stop condition I wrote, and a script that proves it.

## The problem

Every startup CRM gets messy: duplicate companies, accounts nobody owns, deals stuck in stages that don't exist, a pipeline report that doesn't match the deals. Cleaning it usually means someone fixing rows one by one and checking their own work.

## What's here

| File | What it does |
|---|---|
| `crm/` | A fake B2B SaaS CRM: 54 account rows (50 real companies plus 4 duplicates), 80 contacts, 60 deals, and a review queue (`needs_review.csv`) for what a human has to decide |
| `reports/pipeline_summary.csv` | A pipeline report that's out of date on purpose |
| `RULES.md` | The business rules: who owns what, valid stages, how to merge duplicates, what can and can't be fixed |
| `clean.py` | The repeatable cleanup. Normalizes every field, merges duplicate accounts by domain, validates what's left, and rebuilds the report |
| `check.py` | The referee. Runs 10 checks, prints PASS or FAIL for each, and only reads files |
| `generate_data.py` | Resets everything back to the messy starting point |
| `GOAL.md` | My stop condition for Claude |

The mess is planted on purpose: 4 duplicate accounts, 10 accounts with the wrong owner or none, 4 fake deal stages, 3 bad emails, 3 Closed Won deals with no amount, 2 deals pointing at accounts that don't exist, and a stale pipeline report. Some of these can't be fixed from the data. The right move there is to flag them for a human, not make something up.

`check.py` also catches cheating. If rows get deleted to make problems disappear, or the review queue gets used to dodge fixable problems, the check fails.

## Run it

You'll need Python 3. No installs needed.

```bash
python3 generate_data.py   # reset to the mess
python3 check.py           # see what's broken
python3 clean.py           # clean it
python3 check.py           # 10 of 10
```

Or, in Claude Code from this folder, run `/goal` with the stop condition from `GOAL.md` and let Claude do it.

## How clean.py works

It runs in four steps, in order, and gives the same result every time:

1. **Normalize.** Trim spaces, fix casing, fix emails (lowercase, no spaces, one `@`), and map stage typos to real stages (`Prospecting` becomes Discovery).
2. **Merge.** Accounts with the same domain are the same company. The oldest ID survives. Any field that's blank on the survivor is copied from the duplicate. If both have different values, the survivor's value is kept and the conflict is printed. Contacts and deals move to the survivor before the duplicate is deleted. Then owners are set from region.
3. **Validate.** Anything the rules can't fix goes to `crm/needs_review.csv` instead of being guessed.
4. **Report.** Rebuild `reports/pipeline_summary.csv` from the cleaned deals.

On the starting mess, it merges 4 accounts (54 to 50), keeps all 80 contacts and 60 deals, and sends 9 records to a human:

- 3 Closed Won deals with no amount (D002, D004, D005)
- 2 deals pointing at accounts that don't exist (D031, D056)
- 3 deals named for a different company than the account they sit on (D007, D019, D044)
- 1 contact whose email is just "n/a" (C058)

The 10th check is the one that catches deals on the wrong account. It was added after the first run, below.

## Result

First run: it went from **1 of 9 checks to 9 of 9 in 1 round**, which took about a minute and 7.3k tokens.

- Merged 4 duplicate accounts and moved their 4 contacts and 3 deals over to the kept account
- Set 6 missing owners, fixed 4 fake stages and cleaned up 2 bad emails
- Rebuilt the pipeline report from the deals
- Sent 6 records to a human instead of guessing: 3 Closed Won deals with no amount, 2 deals pointing at accounts that don't exist, and 1 contact whose email was just "n/a"

I didn't take its word for it. I re-ran the check myself and compared everything against a fresh copy of the original mess. No amounts were changed, no accounts were made up, nothing was deleted, and the only account links that moved were the 7 on duplicates.

The best part wasn't on the checklist. Claude noticed that 3 deals sitting on duplicate accounts had names that didn't match (like an "Ample Freight" deal attached to Nimbus Labs). It followed the merge rule but flagged them for me instead of quietly moving on. No check covered that, and that's why the prompt asks for a full report at the end.

## Reporting with SQL

Once the CRM was clean, I wanted to see if it could answer the questions a sales leader would actually ask. I picked three:

1. How much open pipeline is there in each region?
2. What's each owner's win rate, and how much have they closed?
3. Which owners have open deals past their close date, and how much is in them?

Each question is a DuckDB query in `sql/` that reads the CSVs directly. Each one has a check in `sql/checks/` that compares the answer against the raw deals file. DuckDB is installed in a `.venv`, and one command reruns everything from `builder-portfolio/`:

```bash
.venv/bin/python crm-cleanup-loop/run.py
```

What the checks caught:

- **A join can silently lose money.** Region lives on accounts, so open pipeline needs a join. An inner join quietly dropped 2 deals worth $108K because their accounts don't exist (the same 2 orphans in `needs_review.csv`). The totals check showed $1.71M after the join against $1.82M in the deals file. The query uses a left join instead, so those deals show up with a blank region rather than disappearing.
- **Missing amounts stay missing.** 3 Closed Won deals have no amount. The win rate query counts them and reports how many are missing per owner, but doesn't fill them in, so the closed-won totals are low by an unknown amount.
- **The overdue numbers come from the fake data, not from the reps.** 44 of 46 open deals are past their close date. That's because the generator picks a random close date across all of 2026, and the data was made in December, so almost every date was already in the past. On real data this query would be useful. Here it mostly shows how the mock data was built.

## Loading it into a real database

CSVs are basically spreadsheets. They'll take anything you type. So I loaded the cleaned data into a DuckDB database with rules turned on:

- every account and deal ID has to be unique
- every deal and contact has to point at an account that actually exists
- amounts have to be numbers, and stage has to be one of the 6 real stages

Then I tried to sneak in three bad rows: a duplicate account, a deal on a company that doesn't exist, and an amount typed as "forty-eight thousand." The database rejected all three. A copy of the CSVs took all three without a single error.

The 2 orphan deals (D031, D056) can't go in the main table, so they land in deals_needs_review with the reason. Nothing gets lost: $1.71M in deals plus $108K in review is the same $1.818M as the CSVs.

What the rules can't catch: the 3 deals filed under the wrong company still loaded fine. A rule can check that an account exists, not that it's the right one. That still takes the cleanup check and a person.

To rebuild and test (from `builder-portfolio/`):

```bash
.venv/bin/python crm-cleanup-loop/build_db.py
.venv/bin/python crm-cleanup-loop/prove_db.py
.venv/bin/python crm-cleanup-loop/check_db.py
```

## What I'd do next

- **Make it harder.** The first run passed in one round, so the loop never had to retry. A messier dataset would show whether it actually learns from a failed check.
- **Point it at a real tool.** Same loop, but against a Google Sheet or a CRM like HubSpot, through a connector.
- **Fix the report inputs.** Get owners to repoint D031 and D056 to real accounts, fill the 3 missing Closed Won amounts, and regenerate close dates relative to today so the overdue query means something.
