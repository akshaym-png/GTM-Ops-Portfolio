# Demo request fit check (n8n)

**Problem:** At most B2B startups, SDRs check every inbound demo request by hand: look the company up, decide if it's a fit, then book a meeting or disqualify. It's slow, and disqualified leads often never get logged.

**What I built:** An n8n workflow that takes a demo request from a form and checks two rules: more than 50 employees, and US-based. Fits get tagged `fit`, everything else gets tagged `DQ`, so every lead gets a decision in seconds.

**How to run it:** Import `workflow.json` into n8n (3.x), open the form, and submit a test lead.

**What I'd add next:** Look up headcount and country automatically instead of asking on the form, send fits to Slack for an SDR to approve, and log every DQ in the CRM.