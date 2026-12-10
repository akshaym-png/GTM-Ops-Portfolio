<!--period:2026-10-->
<!-- Example of tone and tagging (an excerpt, not a full page). Take numbers from the CSVs, never from here. tests/run_tests.sh traces it. -->
## Headline

ARR ended October at <!--src:bridge.end_arr@2026-10-->$5,898,000, with <!--src:bridge.new_arr@2026-10-->$284,400 of new ARR from first-time customers. NRR was <!--src:retention.nrr_pct@2026-10-->131.0%. GRR was <!--src:retention.grr_pct@2026-10-->74.3%: before any expansion, the customers paying a year ago still pay <!--src:retention.cohort_arr_now_capped@2026-10-->$820,800 of the <!--src:retention.cohort_arr_then@2026-10-->$1,104,000 they paid then.

## What moved

- Churn was <!--src:bridge.churn_arr@2026-10-->-$211,200, the largest loss. Contraction was <!--src:bridge.contraction_arr@2026-10-->-$45,600.
- Customers who came back after cancelling added <!--src:bridge.reactivation_arr@2026-10-->$10,800. They're counted on their own line, apart from new ARR, which counts first-time customers only.

## Retention

The cohort is the <!--src:retention.cohort_customers@2026-10-->39 customers paying at the end of <!--src:retention.base_month@2026-10-->2025-10, measured on what those same customers pay now. They paid <!--src:retention.cohort_arr_then@2026-10-->$1,104,000 of ARR then. Counting no customer above what they paid then, they pay <!--src:retention.cohort_arr_now_capped@2026-10-->$820,800 now: that's what's left before any expansion, and it gives GRR of <!--src:retention.grr_pct@2026-10-->74.3%. With expansion they pay <!--src:retention.cohort_arr_now@2026-10-->$1,446,000, an NRR of <!--src:retention.nrr_pct@2026-10-->131.0%.

## Open data flags

These are what-ifs. Reported figures and `events.csv` are unchanged, and every flag stays open in the log.

**mrr_after mismatch, C150, E00075.** <!--src:flags.note@E00075-->mrr_after is 23500 but the running total of mrr_change is 22500 (off by 1000)<!--/src-->. The wrong balance carries forward from January.

| Metric | Reported | If corrected | Change |
|---|---:|---:|---:|
| Start ARR | <!--src:flag_impact.reported@mrr_after_mismatch:C150|start_arr|2026-10-->$5,377,200 | <!--src:flag_impact.if_corrected@mrr_after_mismatch:C150|start_arr|2026-10-->$5,365,200 | <!--src:flag_impact.change@mrr_after_mismatch:C150|start_arr|2026-10-->-$12,000 |
| End ARR | <!--src:flag_impact.reported@mrr_after_mismatch:C150|end_arr|2026-10-->$5,898,000 | <!--src:flag_impact.if_corrected@mrr_after_mismatch:C150|end_arr|2026-10-->$5,886,000 | <!--src:flag_impact.change@mrr_after_mismatch:C150|end_arr|2026-10-->-$12,000 |
| NRR | <!--src:flag_impact.reported@mrr_after_mismatch:C150|nrr_pct|2026-10-->131.0% | <!--src:flag_impact.if_corrected@mrr_after_mismatch:C150|nrr_pct|2026-10-->129.9% | <!--src:flag_impact.change@mrr_after_mismatch:C150|nrr_pct|2026-10-->-1.1 pts |

- C004, E00276 and E00277: no effect on 2026-10 figures. Both events are dated 2026-11-22, after October.
- C032, E00102: no effect on 2026-10 figures. The copy repeats the original balance.
