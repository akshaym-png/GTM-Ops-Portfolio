# GTM Builds

Hey, I'm Akshay. I'm a 2026 Michigan Ross grad. I studied business, but I love software, and AI gives business people like me the ability to actually build things. So I'm using it to build GTM and ops systems.

## What this repo is

When I was a kid, I'd shoot around in the driveway and play out scenarios in my head: down 2, five seconds left, Game 7. This repo is the adult version of that. I make up problems I'd run into in a GTM or ops role at a software startup, then ship a fix.

It's also where I keep everything I build while learning to automate the work sales and ops teams do by hand: workflows, data enrichment, and AI agents. 

Each project will get its own folder and README covering what it does, how to run it, and what I learned.

## What's in it so far

| Project | What it does | Status |
|---|---|---|
| `fetch_users.py` | My first warm-up. Calls a public API, reads the JSON that comes back, and prints each user with the company they work for. | ✅ Done |
| [Demo request fit check (n8n)](demo-fit-check/) | Form → Apollo enrichment → fit, DQ or needs review → every lead logged to a Google Sheet → fits sent to Slack for an SDR to approve. | ✅ Done |
| [CRM cleanup loop](crm-cleanup-loop/) | A fake startup CRM with planted mess. I write the rule for "done", and Claude loops until a check script proves every rule passes. Anything it can't fix goes to a human, never a guess. Then SQL queries (DuckDB) on the cleaned data answer pipeline by region, win rate by owner, and overdue deals, each with a check that the totals add up. | ✅ Done |
| [Board metrics pack](board-metrics/) | A fake billing log → monthly ARR bridge, NRR and GRR (DuckDB) → data flags with the dollar impact of each → a one-page board commentary written by a Claude Code skill. Every number on the page is tagged to the CSV cell it came from, and check scripts fail the page if a number doesn't match or a known data problem is missing. | ✅ Done |

## Run fetch_users.py

You'll need Python 3. No installs needed, since it only uses Python's built-in libraries.

```bash
python3 fetch_users.py
```

## Get in touch

If you're building in GTM, ops, or AI tooling and want to talk, email me at akshaym1118@gmail.com.
