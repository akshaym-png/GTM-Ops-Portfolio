<!--period:2026-11-->
# Board commentary: 2026-11

*Fictional company. Source: `board-metrics/output/`, check.py passed on 2026-12-09. Definitions: `board-metrics/DEFINITIONS.md`.*

## Headline

ARR closed the month at <!--src:bridge.end_arr@2026-11-->$6,733,200, with <!--src:bridge.new_arr@2026-11-->$495,600 of new ARR from first-time customers. Net revenue retention was <!--src:retention.nrr_pct@2026-11-->121.3%. Gross revenue retention was <!--src:retention.grr_pct@2026-11-->68.6%: before any expansion, the customers paying a year ago still pay <!--src:retention.cohort_arr_now_capped@2026-11-->$1,029,600 of the <!--src:retention.cohort_arr_then@2026-11-->$1,501,200 they paid then.
One open data flag changes this month's figures: a mis-keyed balance for C150 (E00075, dated in January and carried forward until E00270 on 2026-11-16) overstates start ARR and understates expansion. End ARR, NRR and GRR are not affected by it.

## ARR bridge

| Start | New | Reactivation | Expansion | Contraction | Churn | End |
|---:|---:|---:|---:|---:|---:|---:|
| <!--src:bridge.start_arr@2026-11-->$5,898,000 | <!--src:bridge.new_arr@2026-11-->$495,600 | <!--src:bridge.reactivation_arr@2026-11-->$0 | <!--src:bridge.expansion_arr@2026-11-->$531,600 | <!--src:bridge.contraction_arr@2026-11-->-$37,200 | <!--src:bridge.churn_arr@2026-11-->-$154,800 | <!--src:bridge.end_arr@2026-11-->$6,733,200 |

## What moved

- Expansion from existing customers (<!--src:bridge.expansion_arr@2026-11-->$531,600) was the largest line, ahead of new ARR (<!--src:bridge.new_arr@2026-11-->$495,600).
- Churn was <!--src:bridge.churn_arr@2026-11-->-$154,800, the largest loss. Contraction was smaller at <!--src:bridge.contraction_arr@2026-11-->-$37,200.
- No customers came back this month: reactivation was <!--src:bridge.reactivation_arr@2026-11-->$0. Returning customers are counted on their own line, apart from new ARR, which counts first-time customers only.
- The C004 downgrade sits in contraction, not churn (see flags).

## Retention

The cohort is the <!--src:retention.cohort_customers@2026-11-->44 customers paying at the end of <!--src:retention.base_month@2026-11-->2025-11, measured on what those same customers pay now. They paid <!--src:retention.cohort_arr_then@2026-11-->$1,501,200 of ARR then. Counting no customer above what they paid then, they pay <!--src:retention.cohort_arr_now_capped@2026-11-->$1,029,600 now: that's what's left before any expansion, and it gives GRR of <!--src:retention.grr_pct@2026-11-->68.6%. With expansion they pay <!--src:retention.cohort_arr_now@2026-11-->$1,820,400, an NRR of <!--src:retention.nrr_pct@2026-11-->121.3%.

## Open data flags

The what-ifs below rerun the same bridge and retention queries on a corrected copy of the log. They're what-ifs only: the reported figures above and `events.csv` are unchanged, and every flag stays open in the log until someone fixes the source.

**mrr_after mismatch, C150, E00075.** <!--src:flags.note@E00075-->mrr_after is 23500 but the running total of mrr_change is 22500 (off by 1000)<!--/src-->. The wrong balance carries forward until E00270 on 2026-11-16 resets it, so it lands in this month's start and expansion.

| Metric | Reported | If corrected | Change |
|---|---:|---:|---:|
| Start ARR | <!--src:flag_impact.reported@mrr_after_mismatch:C150|start_arr|2026-11-->$5,898,000 | <!--src:flag_impact.if_corrected@mrr_after_mismatch:C150|start_arr|2026-11-->$5,886,000 | <!--src:flag_impact.change@mrr_after_mismatch:C150|start_arr|2026-11-->-$12,000 |
| Expansion | <!--src:flag_impact.reported@mrr_after_mismatch:C150|expansion_arr|2026-11-->$531,600 | <!--src:flag_impact.if_corrected@mrr_after_mismatch:C150|expansion_arr|2026-11-->$543,600 | <!--src:flag_impact.change@mrr_after_mismatch:C150|expansion_arr|2026-11-->+$12,000 |

- C004 cancel + new on the same day (E00276, E00277): no effect on 2026-11 figures. Each customer's changes within a month are combined into one movement, so the bridge already shows it as a contraction rather than churn plus new. The log is still mis-coded.
- C140 mrr_after mismatch (E00146): no effect on 2026-11 figures.
- C015 one-month spike (E00004, E00006): no effect on 2026-11 figures.
- C032 duplicate (E00102): no effect on 2026-11 figures.
- C146 duplicate (E00228): no effect on 2026-11 figures.
