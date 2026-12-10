# Metric definitions

These are the definitions the board pack uses. Code computes every number; this file says what the number means. Anything marked OPEN hasn't been decided yet, and any metric that depends on it should be reported both ways (or held back) until it is.

All amounts come from `events.csv`. A customer's MRR on a date is the `mrr_after` of their latest event on or before that date (0 if they have no event yet or their latest event is a cancel). Month-end snapshots use the last calendar day of the month.

## ARR (annual recurring revenue)

Total MRR across all customers at a point in time, times 12. It's a snapshot, so "ARR at 31 Oct 2026" means MRR on that date times 12. Annual and multi-year contracts count at their monthly equivalent (contract value divided by months in the term), not at the amount billed up front.

## New ARR

ARR added in a period by customers whose first-ever event falls in that period. Measured as their MRR at the end of the period times 12. Upgrades by existing customers aren't new ARR, even large ones.

## Expansion

ARR added in a period by customers who were already paying at the start of it: upgrades, added seats, moves to a higher plan. Measured as the increase in MRR times 12.

## Contraction

ARR lost in a period by customers who are still paying at the end of it: downgrades, removed seats, moves to a lower plan. Their MRR went down but didn't reach 0.

## Churn

ARR lost in a period by customers whose MRR went to 0 (a cancel). The full MRR they had before cancelling, times 12, counts as churned. Revenue churn is the headline number here. Logo churn (count of customers lost) can sit beside it, but don't mix the two in one ratio.

## Net revenue retention (NRR), trailing 12 months

Take every customer who was paying 12 months before the measurement date. NRR is their combined ARR today divided by their combined ARR 12 months ago. Expansion, contraction and churn from that group all count. New customers who joined during the 12 months are left out of both the top and the bottom. Above 100% means the existing base grew on its own.

## Gross revenue retention (GRR), trailing 12 months

Same group and same denominator as NRR, but expansion doesn't count. Each customer's ARR today is capped at what it was 12 months ago, so GRR only shows losses (contraction plus churn) and can't go above 100%.

## Decisions

**D1 (was OPEN-1): Reactivations get their own line in the ARR bridge.** Decided 2026-12-09. When a customer cancels and later comes back (`event_type = reactivate`), the ARR they bring back is reported as "reactivation", not as new ARR. New ARR counts first-time customers only.
Reason: new ARR should mean new logos.

**D2 (was OPEN-2): NRR and GRR use a cohort snapshot.** Decided 2026-12-09. Take the customers who were paying 12 months before the measurement date and compare their ARR now to their ARR then, as defined in the NRR and GRR sections above. A customer who churned and reactivated inside the window counts at whatever they pay today.
Reason: it's the common definition boards compare against.

**D3 (was OPEN-3): Movements net per customer per month.** Decided 2026-12-09. Each customer's MRR change within a calendar month is netted to one figure and then classified as new, expansion, contraction, churn or reactivation.
Required with it: before netting, flag every same-day cancel + new for one customer as a suspected mis-coded downgrade and report its event_ids, so netting never hides it. The flag is reported, not fixed.
Reason: it's standard for a monthly bridge.
