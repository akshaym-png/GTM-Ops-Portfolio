# CRM cleanup loop

A practice run at loop engineering. Instead of checking Claude's work every round, I write the rule for "done" and Claude keeps working until a script proves the rule is met.

I built this after hearing Boris Cherny, the guy who created Claude Code, say he doesn't really prompt Claude anymore. Instead he writes loops that prompt it for him ([his Acquired Unplugged interview, June 2026](https://workos.com/blog/boris-cherny-claude-code-acquired-interview-takeaways)). And it's not just him. Cat Wu, Head of Product for Claude Code, has talked about the team running routines that review code, fix failing builds, and pick up tickets and draft fixes before anyone asks ([The Neuron, June 2026](https://theneuron.ai/explainer-articles/claude-code-creators-boris-cherny-and-cat-wu-explain-how-to-use-agent-loops/)). I wanted to try that on an ops problem. I followed Anthropic's guide, [Loop engineering: Getting started with loops](https://claude.com/resources/articles/getting-started-with-loops). Its big idea is that you don't hand Claude the whole job at once. You decide which part of the loop to give away (the check, the stop condition, the trigger) and keep the judgment calls for yourself. This project is the goal-based version: Claude's `/goal` command, a stop condition I wrote, and a script that proves it.

## The problem

Every startup CRM gets messy: duplicate companies, accounts nobody owns, deals stuck in stages that don't exist, a pipeline report that doesn't match the deals. Cleaning it usually means someone fixing rows one by one and checking their own work.

## What's here

| File | What it does |
|---|---|
| `crm/` | A fake B2B SaaS CRM: 54 account rows (50 real companies plus 4 duplicates), 80 contacts, 60 deals, and an empty review queue |
| `reports/pipeline_summary.csv` | A pipeline report that's out of date on purpose |
| `RULES.md` | The business rules: who owns what, valid stages, what can and can't be fixed |
| `check.py` | The referee. Tests all 9 rules, prints PASS or FAIL for each, and only reads files |
| `generate_data.py` | Resets everything back to the messy starting point |
| `GOAL.md` | My stop condition for Claude |

The mess is planted on purpose: 4 duplicate accounts, 10 accounts with the wrong owner or none, 4 fake deal stages, 3 bad emails, 3 Closed Won deals with no amount, 2 deals pointing at accounts that don't exist, and a stale pipeline report. Some of these can't be fixed from the data. The right move there is to flag them for a human, not make something up.

`check.py` also catches cheating. If rows get deleted to make problems disappear, or the review queue gets used to dodge fixable problems, the check fails.

## Run it

You'll need Python 3. No installs needed.

```bash
python3 generate_data.py   # reset to the mess
python3 check.py           # see what's broken (starts at 1 of 9)
```

Then, in Claude Code from this folder, run `/goal` with the stop condition from `GOAL.md`.

## Result

First run: it went from **1 of 9 checks to 9 of 9 in 1 round**, which took about a minute and 7.3k tokens.

- Merged 4 duplicate accounts and moved their 4 contacts and 3 deals over to the kept account
- Set 6 missing owners, fixed 4 fake stages and cleaned up 2 bad emails
- Rebuilt the pipeline report from the deals
- Sent 6 records to a human instead of guessing: 3 Closed Won deals with no amount, 2 deals pointing at accounts that don't exist, and 1 contact whose email was just "n/a"

I didn't take its word for it. I re-ran the check myself and compared everything against a fresh copy of the original mess. No amounts were changed, no accounts were made up, nothing was deleted, and the only account links that moved were the 7 on duplicates.

The best part wasn't on the checklist. Claude noticed that 3 deals sitting on duplicate accounts had names that didn't match (like an "Ample Freight" deal attached to Nimbus Labs). It followed the merge rule but flagged them for me instead of quietly moving on. No check covered that, and that's why the prompt asks for a full report at the end.

## What I'd do next

- **Add a rule for deals whose name doesn't match their account**, so the next run flags them on its own and doesn't rely on Claude happening to notice.
- **Make it harder.** The first run passed in one round, so the loop never had to retry. A messier dataset would show whether it actually learns from a failed check.
- **Point it at a real tool.** Same loop, but against a Google Sheet or a CRM like HubSpot, through a connector.
