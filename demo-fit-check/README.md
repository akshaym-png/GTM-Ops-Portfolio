# Demo request fit check (n8n)

**Problem:** Inbound demo requests get checked by hand: look up the company, decide if it's a fit, ping a rep, book or disqualify. It's slow, there's no record of what came in, and leads with personal emails or unknown companies get silently thrown out.

**What I built:** An n8n workflow that takes a demo request form, looks the company up in Apollo, scores it, logs every lead to a Google Sheet, and asks an SDR in Slack to approve the good ones.

1. **Enrich:** pulls the email domain and calls Apollo's enrichment API. 10-second timeout and 2 tries, so a slow Apollo can't leave a lead hanging.
2. **Score:** every lead ends up in one of three buckets:
   - **Fit:** more than 50 employees and US-based
   - **DQ:** a real company that doesn't match
   - **Needs review:** personal email, unknown domain, or Apollo is down
3. **Log:** every lead goes into a Google Sheet, matched on email, so a repeat submission updates the row instead of creating a duplicate.
4. **Approve:** fits get posted to a Slack channel with Approve / Decline buttons. The workflow waits for the SDR, then writes the decision and the time back to the sheet.

**What I learned:**
- A 200 response isn't proof the data is there. Apollo returns "success" with an empty result for Gmail and fake domains, so the workflow checks that a company actually came back before scoring it.
- Log first, then ask for approval. The Slack step pauses until someone clicks. If the lead wasn't saved first and nobody clicks (or n8n restarts), it's gone.
- `Jordan.Lee@ramp.com` and `jordan.lee@ramp.com` are two different people to a computer. I trim and lowercase emails before matching, or the sheet fills up with duplicates.
- `localhost` only works when the request comes from my own computer. That's why the Slack buttons open a page in my browser instead of working inside Slack: Slack's servers can't reach my laptop.

**How to run it:** Import `workflow.json` into n8n, then add three credentials: Apollo (Header Auth, `x-api-key`), Google Sheets (OAuth2) and Slack (bot token with `chat:write`). Point both Sheet nodes at your own sheet with these columns: `submitted_at, name, email, company, domain, employees, verdict, reason, sdr_decision, decided_at, execution_id`. Put your Slack channel ID in the Slack node, publish, and submit the form.

**Next:**
- Host n8n on a server so it runs when my laptop is closed, and switch to in-Slack approvals that record who approved.
- Add a raw submissions tab. Updating rows in place keeps the sheet clean but loses the history of repeat requests.
- Use one time zone for every timestamp. Right now `submitted_at` is New York time and `decided_at` is UTC.
