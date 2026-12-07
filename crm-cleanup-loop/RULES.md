# CRM rules

These are the business rules for this fake CRM. Anyone cleaning it, human or Claude, follows them. `check.py` tests every one.

## Accounts
- **One account per company.** Two rows with the same domain are the same company. Keep the row with the lowest `account_id`, delete the other, and repoint its contacts and deals to the kept one.
- **Field-level merge:** the lowest `account_id` survives. Before deleting the duplicate, copy any field that is blank on the survivor from the duplicate. If both have different non-blank values, keep the survivor's value and list the conflict in your hand-back.
- **Owner comes from region.** NA-East → Priya Shah. NA-West → Marcus Lee. EMEA → Sofia Romero.

## Deals
- **Valid stages:** Discovery, Demo, Proposal, Negotiation, Closed Won, Closed Lost.
- **Fixing bad stages:** fix obvious typos and casing (`closed won` → Closed Won). `Prospecting` isn't a stage here; it maps to Discovery.
- **Closed Won needs an amount.** Never guess an amount. If it's missing, send the deal to review.
- **Every deal points at a real account.** If the account doesn't exist, don't invent one and don't delete the deal. Send it to review.
- **A deal's name should start with its account's name.** If it names a different company, the deal is probably on the wrong account. Don't repoint it; send it to review as `account_mismatch`.

## Contacts
- **Emails must be valid.** Fix obvious formatting (extra spaces, capitals, a doubled `@`). If there's no real email to recover, send it to review.

## The review queue (`crm/needs_review.csv`)
- It's for problems the rules can't fix: `missing_amount`, `orphan_account`, `invalid_email`, `account_mismatch`.
- One row per record: `record_type, record_id, issue, note`.
- Don't use it to dodge fixable problems.

## Never
- Delete deals or contacts.
- Make up data (amounts, accounts, emails).

## The pipeline report (`reports/pipeline_summary.csv`)
- One row per open stage (Discovery, Demo, Proposal, Negotiation) with `deal_count` and `total_amount`, computed from `crm/deals.csv`.
