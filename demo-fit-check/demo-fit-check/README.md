# Demo request fit check (n8n)

**Problem:** Inbound demo requests get checked by hand: look up the company, decide if it's a fit, book or disqualify. It's slow, and leads with personal emails or unknown companies get silently thrown out.

**What I built:** An n8n workflow that takes a demo request form, pulls the email domain, and looks the company up in Apollo's enrichment API. Every lead ends in one of three places:
- **Fit:** more than 50 employees and US-based
- **DQ:** a real company that doesn't match
- **Needs review:** personal email, unknown domain, or Apollo is down (retries 3 times first)

**What I learned:** A 200 response isn't proof the data is there. Apollo returns "success" with an empty result for Gmail and fake domains, so the workflow checks that a company actually came back before scoring it.

**How to run it:** Import `workflow.json` into n8n 3.x, add a Header Auth credential with your Apollo API key (`x-api-key`), and submit the form.

**Next:** Send fits to Slack for an SDR to approve, and log every lead to a Google Sheet.