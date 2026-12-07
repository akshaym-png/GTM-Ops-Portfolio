# Stop condition

This is the instruction I give Claude Code with `/goal`. Paste everything in the box after `/goal`.

```
Clean the CRM in crm/ and the report in reports/ following RULES.md, until python3 check.py prints "10 of 10 checks pass". Run check.py after every round of changes, not just at the end, and paste its full output when you stop. Saying it passes doesn't count. Never invent data: no made-up amounts, no new accounts, no new emails, and no pointing a deal or contact at an account you guessed. Never delete deals or contacts. Anything the rules can't fix goes in crm/needs_review.csv, with a note saying why. Stop after 5 rounds. When you stop, whether you passed or not, give me: 1) the last check.py output, 2) every check still failing, with the record IDs and why you couldn't fix them, 3) the full needs_review list, 4) a count of what you changed, by type (merged, owners set, stages fixed, emails fixed).
```

## Why each part is there

| Part | Line in the instruction | What it stops |
|---|---|---|
| Done | "until check.py prints 10 of 10 checks pass" | Claude deciding for itself that it's "clean enough" |
| Evidence | "run check.py after every round... paste its full output... saying it passes doesn't count" | Claude claiming success without proof |
| Guardrails | "never invent data... never delete" | The cheats check.py can't see: a made-up $48,000 still passes the checks, and so does a deal pointed at the wrong company if its name was changed to match |
| Cap | "stop after 5 rounds" | A broken loop burning tokens forever |
| Hand-back | the 4-item report | A vague "here's what I did" I can't act on |
